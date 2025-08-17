"""Enhanced models with flexible keyword matching."""
from typing import List, Optional, Dict, Set
import re

class KeywordUsage:
    """Represents where and how a keyword is used."""
    
    def __init__(self, location_type: str, location_name: str, file_path: str, line_number: int):
        self.location_type = location_type  # 'test_case', 'keyword', 'setup', 'teardown'
        self.location_name = location_name  
        self.file_path = file_path
        self.line_number = line_number
        self.context_step = ""  
        self.arguments_used: List[str] = []  
    
    def __str__(self) -> str:
        return f"Used in {self.location_type} '{self.location_name}' at {self.file_path}:{self.line_number}"

def normalize_keyword_name(name: str) -> str:
    """Normalize keyword name according to Robot Framework rules.
    
    Robot Framework keyword matching is:
    - Case insensitive
    - Ignores spaces vs underscores
    - Multiple spaces = single space
    - Ignores leading/trailing whitespace
    """
    if not name:
        return ""
    
    # Convert to lowercase
    normalized = name.lower().strip()
    
    # Replace underscores with spaces
    normalized = normalized.replace('_', ' ')
    
    # Replace multiple spaces/tabs with single space
    normalized = re.sub(r'\s+', ' ', normalized)
    
    # Remove extra whitespace
    normalized = normalized.strip()
    
    return normalized

class Keyword:
    """Enhanced keyword class with usage tracking and flexible matching."""
    
    def __init__(self, name: str, line_number: Optional[int] = None):
        self.name = name
        self.normalized_name = normalize_keyword_name(name)
        self.line_number = line_number
        self.arguments: List[str] = []
        self.steps: List[str] = []
        self.documentation: Optional[str] = None
        self.keyword_type = "user"  # user, library, builtin
        self.file_path: Optional[str] = None
        
        # Usage tracking
        self.used_in: List[KeywordUsage] = []
        self.calls_keywords: Set[str] = set()  # normalized names
        self.return_values: List[str] = []
        
        # Metadata
        self.tags: List[str] = []
        self.timeout: Optional[str] = None
    
    def add_usage(self, usage: KeywordUsage) -> None:
        """Add a usage location for this keyword."""
        self.used_in.append(usage)
    
    def add_called_keyword(self, keyword_name: str) -> None:
        """Add a keyword that this keyword calls."""
        self.calls_keywords.add(normalize_keyword_name(keyword_name))
    
    def extract_called_keywords(self) -> None:
        """Extract keyword calls from steps."""
        for step in self.steps:
            keywords = self._extract_keywords_from_step(step)
            for keyword in keywords:
                self.add_called_keyword(keyword)
    
    def _extract_keywords_from_step(self, step: str) -> List[str]:
        """Extract potential keyword calls from a step."""
        # Remove variable assignments like ${var}= or ${var} =
        step = re.sub(r'^\s*\${[^}]+}\s*=\s*', '', step)
        step = re.sub(r'^\s*@{[^}]+}\s*=\s*', '', step)
        step = re.sub(r'^\s*&{[^}]+}\s*=\s*', '', step)
        step = step.strip()
        
        if not step:
            return []
        
        # Handle different step formats
        # Format 1: Keyword    arg1    arg2    arg3
        if '\t' in step:
            parts = step.split('\t')
            keyword_name = parts[0].strip()
        # Format 2: Keyword    arg1    arg2 (multiple spaces)
        elif '  ' in step:  # At least 2 spaces
            parts = re.split(r'\s{2,}', step)
            keyword_name = parts[0].strip()
        # Format 3: Single keyword or keyword with single-space args
        else:
            keyword_name = step
        
        # Skip empty keywords
        if not keyword_name:
            return []
        
        # Skip common control flow keywords
        control_keywords = {
            'if', 'else', 'else if', 'elseif', 'end', 'for', 'while', 
            'try', 'except', 'finally', 'continue for loop', 'exit for loop',
            'return', 'pass execution', 'fail', 'skip', 'run keyword if',
            'run keyword unless', 'run keywords'
        }
        
        if normalize_keyword_name(keyword_name) in control_keywords:
            return []
        
        return [keyword_name]
    
    def get_signature(self) -> str:
        """Get keyword signature with arguments."""
        if not self.arguments:
            return self.name
        return f"{self.name}({', '.join(self.arguments)})"
    
    def get_usage_count(self) -> int:
        """Get total usage count."""
        return len(self.used_in)
    
    def get_code(self) -> str:
        """Get keyword implementation as string."""
        return "\n".join(self.steps)

class TestCase:
    """Enhanced test case with keyword tracking."""
    
    def __init__(self, name: str, line_number: Optional[int] = None):
        self.name = name
        self.line_number = line_number
        self.steps: List[str] = []
        self.keywords_used: Set[str] = set()  # normalized keyword names
        self.documentation: Optional[str] = None
        self.tags: List[str] = []
        self.setup: Optional[str] = None
        self.teardown: Optional[str] = None
        self.file_path: Optional[str] = None
    
    def extract_used_keywords(self) -> None:
        """Extract all keywords used in this test case."""
        all_steps = self.steps.copy()
        if self.setup:
            all_steps.append(self.setup)
        if self.teardown:
            all_steps.append(self.teardown)
        
        for step in all_steps:
            keywords = self._extract_keywords_from_step(step)
            for keyword in keywords:
                self.keywords_used.add(normalize_keyword_name(keyword))
    
    def _extract_keywords_from_step(self, step: str) -> List[str]:
        """Extract keywords from a step."""
        # Same logic as Keyword class
        step = re.sub(r'^\s*\${[^}]+}\s*=\s*', '', step)
        step = re.sub(r'^\s*@{[^}]+}\s*=\s*', '', step)
        step = re.sub(r'^\s*&{[^}]+}\s*=\s*', '', step)
        step = step.strip()
        
        if not step:
            return []
        
        if '\t' in step:
            parts = step.split('\t')
            keyword_name = parts[0].strip()
        elif '  ' in step:
            parts = re.split(r'\s{2,}', step)
            keyword_name = parts[0].strip()
        else:
            keyword_name = step
        
        if not keyword_name:
            return []
        
        # Skip control flow keywords
        control_keywords = {
            'if', 'else', 'else if', 'elseif', 'end', 'for', 'while', 
            'try', 'except', 'finally', 'continue for loop', 'exit for loop',
            'return', 'pass execution', 'fail', 'skip', 'run keyword if',
            'run keyword unless', 'run keywords'
        }
        
        if normalize_keyword_name(keyword_name) in control_keywords:
            return []
        
        return [keyword_name]
    
    def get_code(self) -> str:
        """Get test case steps as string."""
        return "\n".join(self.steps)
    
    def get_keyword_names(self) -> List[str]:
        """Get names of all keywords used in this test case."""
        return list(self.keywords_used)

class RobotFile:
    """Enhanced robot file with cross-reference support."""
    
    def __init__(self, file_path: Optional[str] = None):
        self.file_path = file_path
        self.suite_name = ""
        self.test_cases: List[TestCase] = []
        self.keywords: List[Keyword] = []
        self.resources: List[str] = []
        self.libraries: List[str] = []
        self.variables: Dict[str, str] = {}
        self.documentation: Optional[str] = None
        
        # Set suite name from file path
        if file_path:
            import os
            self.suite_name = os.path.splitext(os.path.basename(file_path))[0]
    
    def get_all_keyword_names(self) -> Set[str]:
        """Get all normalized keyword names defined in this file."""
        return {kw.normalized_name for kw in self.keywords}
    
    def test_count(self) -> int:
        return len(self.test_cases)
    
    def keyword_count(self) -> int:
        return len(self.keywords)
    
    def has_tests(self) -> bool:
        return len(self.test_cases) > 0
    
    def has_keywords(self) -> bool:
        return len(self.keywords) > 0