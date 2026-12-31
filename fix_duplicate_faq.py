#!/usr/bin/env python3
"""
Fix Duplicate FAQPage Schemas - REFERENCE ONLY

⚠️  NOTE: This script was used during the initial fix and is kept for reference only.
⚠️  It is NOT part of the production codebase and should NOT be run again.
⚠️  For ongoing validation, use: validate_structured_data.py

This script removes duplicate FAQPage schemas from homepage files.
It keeps the more comprehensive second FAQPage and removes the first one.

Historical Context:
- Used to fix duplicate FAQPage issues detected by Google Search Console
- Fixed all 11 homepage language versions (index.html, index_sv.html, etc.)
- Ran once on November 26, 2025
- All fixes have been validated and committed

The historical fixer parses JSON-LD with Python's JSON parser rather than matching
nested schema structures with regular expressions.
"""

import json
from pathlib import Path


JSON_LD_OPEN = '<script type="application/ld+json">'
JSON_LD_CLOSE = "</script>"
FAQ_SCHEMA_COMMENTS = (
    "<!-- FAQ Schema for SEO -->",
    "<!-- FAQ Schema Markup for SEO -->",
)


def _json_ld_scripts(content: str):
    """Yield JSON-LD script spans and parsed payloads."""
    search_from = 0
    while True:
        script_start = content.find(JSON_LD_OPEN, search_from)
        if script_start == -1:
            return

        payload_start = script_start + len(JSON_LD_OPEN)
        script_end = content.find(JSON_LD_CLOSE, payload_start)
        if script_end == -1:
            raise ValueError("Unclosed JSON-LD script element")

        script_end += len(JSON_LD_CLOSE)
        payload = json.loads(content[payload_start:script_end - len(JSON_LD_CLOSE)])
        yield script_start, payload_start, script_end, payload
        search_from = script_end


def _faqpage_count(value) -> int:
    if isinstance(value, dict):
        return int(value.get("@type") == "FAQPage") + sum(
            _faqpage_count(child) for child in value.values()
        )
    if isinstance(value, list):
        return sum(_faqpage_count(child) for child in value)
    return 0


def _remove_standalone_faqpage(content: str) -> str:
    for script_start, _payload_start, script_end, schema in _json_ld_scripts(content):
        if not isinstance(schema, dict) or schema.get("@type") != "FAQPage":
            continue

        comment_start = -1
        comment_length = 0
        for marker in FAQ_SCHEMA_COMMENTS:
            marker_start = content.rfind(marker, 0, script_start)
            if marker_start > comment_start:
                comment_start = marker_start
                comment_length = len(marker)

        if (
            comment_start == -1
            or content[comment_start + comment_length:script_start].strip()
        ):
            continue

        return content[:comment_start] + content[script_end:]

    return content


def _remove_faqpage_from_graph(content: str) -> str:
    for _script_start, payload_start, script_end, schema in _json_ld_scripts(content):
        if not isinstance(schema, dict) or not isinstance(schema.get("@graph"), list):
            continue

        graph = schema["@graph"]
        faqpage_index = next(
            (
                index
                for index, item in enumerate(graph)
                if isinstance(item, dict) and item.get("@type") == "FAQPage"
            ),
            None,
        )
        if faqpage_index is None:
            continue

        del graph[faqpage_index]
        payload_end = script_end - len(JSON_LD_CLOSE)
        original_payload = content[payload_start:payload_end]
        leading_whitespace = original_payload[
            :len(original_payload) - len(original_payload.lstrip())
        ]
        trailing_whitespace = original_payload[len(original_payload.rstrip()):]
        base_indent = leading_whitespace.rsplit("\n", 1)[-1]
        formatted_payload = json.dumps(schema, ensure_ascii=False, indent=2)
        formatted_payload = formatted_payload.replace("\n", "\n" + base_indent)

        return (
            content[:payload_start]
            + leading_whitespace
            + formatted_payload
            + trailing_whitespace
            + content[payload_end:]
        )

    return content


def fix_duplicate_faqpage(file_path: Path) -> bool:
    """
    Fix duplicate FAQPage in a file.
    Returns True if changes were made.
    
    ⚠️  WARNING: This function is for reference only. Do not run without review.
    """
    print(f"\nProcessing {file_path.name}...")
    
    content = file_path.read_text(encoding='utf-8')
    original_content = content
    
    faqpage_count = sum(
        _faqpage_count(schema) for *_spans, schema in _json_ld_scripts(content)
    )
    if faqpage_count < 2:
        print(f"  ✓ Only {faqpage_count} FAQPage found - no duplicates")
        return False
    
    print(f"  Found {faqpage_count} FAQPage schemas")

    updated_content = _remove_standalone_faqpage(content)
    if updated_content == content:
        updated_content = _remove_faqpage_from_graph(content)

    if updated_content == original_content:
        print("  ⚠️  Could not match known patterns - manual review needed")
        return False

    file_path.write_text(updated_content, encoding="utf-8")
    print(f"  ✓ Removed duplicate FAQPage from {file_path.name}")
    return True


def main():
    """Main entry point."""
    
    # Files to fix
    files_to_fix = [
        'index_nl.html',
        'index_de.html', 
        'index_fr.html',
        'index_es.html',
        'index_he.html',
        'index_ar.html',
        'index_ja.html',
        'index_zh.html'
    ]
    
    current_dir = Path.cwd()
    fixed_count = 0
    
    print("="*80)
    print("DUPLICATE FAQPAGE REMOVAL SCRIPT")
    print("="*80)
    
    for filename in files_to_fix:
        file_path = current_dir / filename
        if file_path.exists():
            if fix_duplicate_faqpage(file_path):
                fixed_count += 1
        else:
            print(f"\n⚠️  {filename} not found")
    
    print("\n" + "="*80)
    print(f"✅ Fixed {fixed_count} files")
    print("="*80)

if __name__ == '__main__':
    main()
