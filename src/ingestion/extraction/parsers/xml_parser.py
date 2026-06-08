import os
import logging
import xml.etree.ElementTree as ET
from src.ingestion.extraction.parsers.base import BaseParser

logger = logging.getLogger(__name__)


class XMLStructureParser(BaseParser):
    """
    Parser for XML files that converts XML structure to Markdown format
    with proper heading nesting.
    """
    
    def __init__(self):
        self.max_heading_level = 6  # Maximum heading level in Markdown

    @property
    def supported_extensions(self) -> set[str]:
        return {".xml"}
    
    def parse(self, file_path: str) -> str:
        """
        Parses XML file and converts it to Markdown with hierarchical structure.
        """
        try:
            # Parse XML file
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            markdown_lines = []
            file_name = os.path.basename(file_path)
            markdown_lines.append(f"# XML Document: {file_name}")
            markdown_lines.append("")
            
            # Add root element information
            if root.tag:
                markdown_lines.append(f"**Root Element:** `{root.tag}`")
                markdown_lines.append("")
            
            # Convert XML tree to markdown
            self._element_to_markdown(root, markdown_lines, level=2)
            
            return "\n".join(markdown_lines)
            
        except ET.ParseError as e:
            logger.error(f"XML parsing error in {file_path}: {e}")
            return f"Error: Invalid XML format - {str(e)}"
        except Exception as e:
            logger.error(f"Error parsing XML file {file_path}: {e}")
            return f"Error parsing XML file: {str(e)}"
    
    def _element_to_markdown(self, element: ET.Element, markdown_lines: list, level: int):
        """
        Recursively converts XML element tree to Markdown format.
        
        Args:
            element: XML element to convert
            markdown_lines: List to append markdown lines to
            level: Current heading level (starting from 2)
        """
        # Limit heading level to maximum
        heading_level = min(level, self.max_heading_level)
        heading_prefix = "#" * heading_level
        
        # Add element name as heading
        element_name = element.tag
        markdown_lines.append(f"{heading_prefix} {element_name}")
        markdown_lines.append("")
        
        # Add attributes if present
        if element.attrib:
            markdown_lines.append("**Attributes:**")
            for attr_name, attr_value in element.attrib.items():
                markdown_lines.append(f"- `{attr_name}`: {attr_value}")
            markdown_lines.append("")
        
        # Add text content if present
        if element.text and element.text.strip():
            text_content = element.text.strip()
            markdown_lines.append(f"**Content:** {text_content}")
            markdown_lines.append("")
        
        # Process child elements
        children = list(element)
        if children:
            for child in children:
                self._element_to_markdown(child, markdown_lines, level + 1)
                
                # Add tail text if present (text after child element)
                if child.tail and child.tail.strip():
                    tail_text = child.tail.strip()
                    markdown_lines.append(f"{tail_text}")
                    markdown_lines.append("")
