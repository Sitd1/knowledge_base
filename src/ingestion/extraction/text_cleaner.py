import re


def clean_markdown(content: str) -> str:
    """
    Cleans markdown content from excessive whitespace and formatting issues.
    Removes double spaces and excessive empty lines to make text more compact.
    
    Args:
        content: Raw markdown text from parser
        
    Returns:
        Cleaned markdown text with reduced spacing
    """
    # Replace tabs with spaces
    content = content.replace('\t', ' ')
    
    # Split into lines
    lines = content.split('\n')
    
    # First pass: clean each line
    cleaned_lines = []
    for line in lines:
        # Strip trailing whitespace
        line = line.rstrip()
        
        # Skip empty lines for now, we'll handle them in next pass
        if not line:
            cleaned_lines.append('')
            continue
        
        # Count leading spaces/indentation
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        
        # Replace multiple spaces with single space in content
        cleaned_content = re.sub(r' {2,}', ' ', stripped)
        
        # Preserve reasonable indentation (max 4 spaces)
        cleaned_line = ' ' * min(indent, 4) + cleaned_content
        cleaned_lines.append(cleaned_line)
    
    # Second pass: intelligently remove empty lines
    result_lines = []
    prev_line = None
    prev_was_empty = False
    
    for i, line in enumerate(cleaned_lines):
        is_empty = not line.strip()
        
        if is_empty:
            # Check if we should keep this empty line
            next_line = cleaned_lines[i + 1] if i + 1 < len(cleaned_lines) else None
            
            # Keep empty line before markdown headers
            if next_line and next_line.strip().startswith('#'):
                if not prev_was_empty:
                    result_lines.append('')
                prev_was_empty = True
                continue
            
            # Skip empty line if previous was also empty
            if prev_was_empty:
                continue
            
            # Skip empty line between short lines (likely table/form data)
            if prev_line and next_line:
                prev_len = len(prev_line.strip())
                next_len = len(next_line.strip())
                # If both surrounding lines are short (< 50 chars), skip empty line
                if prev_len < 50 and next_len < 50:
                    prev_was_empty = False
                    continue
            
            # Skip empty line if next line is very short (likely a label or number)
            if next_line and len(next_line.strip()) < 5:
                prev_was_empty = False
                continue
            
            # Otherwise keep the empty line
            result_lines.append('')
            prev_was_empty = True
        else:
            result_lines.append(line)
            prev_line = line
            prev_was_empty = False
    
    # Join lines
    result = '\n'.join(result_lines)
    
    # Final cleanup: ensure no more than one empty line consecutively
    result = re.sub(r'\n{3,}', '\n\n', result)
    
    # Strip leading/trailing whitespace from entire document
    return result.strip()
