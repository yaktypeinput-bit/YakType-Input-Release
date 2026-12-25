import os
import json
import re
from datetime import datetime, timezone

def parse_frontmatter(content):
    """
    Parses YAML-like frontmatter between '---' delimiters.
    Returns (metadata_dict, remaining_content).
    """
    match = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)', content, re.DOTALL)
    if not match:
        return {}, content
    
    meta_str, actual_content = match.groups()
    metadata = {}
    for line in meta_str.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = value.strip().strip('"')
    
    return metadata, actual_content.strip()

def generate_package():
    # Prompt files live directly in prompt-hub; do not infer metadata from folders.
    script_dir = os.path.dirname(os.path.abspath(__file__))
    prompt_hub_dir = script_dir
    output_file = os.path.join(script_dir, "..", "prompt-package.json")
    
    if not os.path.exists(prompt_hub_dir):
        print(f"Error: Directory '{prompt_hub_dir}' not found.")
        return

    package = {
        "version": "1.0",
        "id": "com.yaktype.release.standard",
        "displayName": "YakType 官方提示词包",
        "author": "YakType Team",
        "description": "来自 YakType-Input-Release 的官方标准提示词集合。",
        "updatedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "prompts": []
    }

    for filename in sorted(os.listdir(prompt_hub_dir)):
        filepath = os.path.join(prompt_hub_dir, filename)
        if not filename.endswith(".md") or filename == "README.md" or not os.path.isfile(filepath):
            continue

        with open(filepath, "r", encoding="utf-8") as f:
            file_content = f.read()
            if not file_content:
                continue

        metadata, content = parse_frontmatter(file_content)

        # Extract title from content if meta name is missing
        if "name" not in metadata:
            first_line = content.splitlines()[0].strip() if content.splitlines() else ""
            name = first_line.lstrip("# ").strip() if first_line.startswith("#") else filename
        else:
            name = metadata["name"]

        # UUID from metadata is mandatory for stable tracking
        # If missing, fallback to filename-based ID (but warn)
        prompt_id = metadata.get("uuid")
        if not prompt_id:
            print(f"Warning: Missing 'uuid' in metadata for {filepath}. Using filename-based ID.")
            prompt_id = os.path.splitext(filename)[0]

        # Model information comes from frontmatter, never from the file path.
        model = metadata.get("model", "General")

        # A built-in UUID determines its category even in older files without type.
        built_in_types = {
            "7864f1dc-0987-4321-a1b2-c3d4e5f60001": "dictation",
            "7864f1dc-0987-4321-a1b2-c3d4e5f60002": "dictation",
            "7864f1dc-0987-4321-a1b2-c3d4e5f60003": "dailySummary",
            "7864f1dc-0987-4321-a1b2-c3d4e5f60004": "rewriteInstruction",
        }
        built_in_type = built_in_types.get(prompt_id.strip().lower())
        prompt_type = metadata.get("type", built_in_type or "dictation")
        if prompt_type not in {"dictation", "rewriteInstruction", "dailySummary"}:
            raise ValueError(f"Unsupported prompt type {prompt_type!r} in {filepath}")
        if built_in_type and prompt_type != built_in_type:
            raise ValueError(f"Prompt type does not match the built-in UUID in {filepath}")

        # Add version if present (useful for tracking updates)
        version = metadata.get("version", "1.0")

        package["prompts"].append({
            "id": prompt_id,
            "name": name,
            "model": model,
            "version": version,
            "type": prompt_type,
            "content": content
        })

    # Sort prompts by name for consistency
    package["prompts"].sort(key=lambda x: x["name"])

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(package, f, ensure_ascii=False, indent=2)
    
    print(f"Successfully generated {output_file} with {len(package['prompts'])} prompts.")

if __name__ == "__main__":
    generate_package()
