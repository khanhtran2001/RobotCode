"""Robot Framework file parser."""
import re
from typing import Optional, List, Dict, Any
from pathlib import Path
from .models import RobotFile, TestCase, Keyword
from .exceptions import RobotParserError

class RobotParser:
    """Parser for Robot Framework files."""
    
    def __init__(self):
        self.current_section = None
        self.current_item = None
        
    def parse_file(self, file_path: str) -> RobotFile:
        """Parse a Robot Framework file."""
        try:
            path = Path(file_path)
            if not path.exists():
                raise RobotParserError(f"File not found: {file_path}")
            
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            return self.parse_content(content, file_path)
            
        except UnicodeDecodeError as e:
            raise RobotParserError(f"Unable to decode file {file_path}: {str(e)}")
        except Exception as e:
            raise RobotParserError(f"Error parsing file {file_path}: {str(e)}")
    
    def parse_content(self, content: str, file_path: Optional[str] = None) -> RobotFile:
        """Parse Robot Framework content."""
        robot_file = RobotFile(file_path)
        lines = content.split('\n')
        
        self.current_section = None
        self.current_item = None
        
        for line_num, line in enumerate(lines, 1):
            try:
                self._parse_line(line, line_num, robot_file)
            except Exception as e:
                print(f"Warning: Error parsing line {line_num} in {file_path}: {e}")
                continue
        
        # Finalize current item
        self._finalize_current_item(robot_file)
        
        return robot_file
    
    def _parse_line(self, line: str, line_num: int, robot_file: RobotFile) -> None:
        """Parse a single line."""
        # Skip empty lines and comments
        stripped_line = line.strip()
        if not stripped_line or stripped_line.startswith('#'):
            return
        
        # Check for section headers
        if stripped_line.startswith('***') and stripped_line.endswith('***'):
            self._finalize_current_item(robot_file)
            self._parse_section_header(stripped_line)
            return
        
        # Check for new test case or keyword
        if not line.startswith(' ') and not line.startswith('\t') and self.current_section in ['test_cases', 'keywords']:
            self._finalize_current_item(robot_file)
            self._parse_item_header(line, line_num, robot_file)
            return
        
        # Parse content based on current section
        if self.current_section == 'settings':
            self._parse_settings_line(line, robot_file)
        elif self.current_section == 'variables':
            self._parse_variables_line(line, robot_file)
        elif self.current_section == 'test_cases' and self.current_item:
            self._parse_test_case_line(line, self.current_item)
        elif self.current_section == 'keywords' and self.current_item:
            self._parse_keyword_line(line, self.current_item)
    
    def _parse_section_header(self, line: str) -> None:
        """Parse section header like *** Test Cases ***."""
        section_name = line.replace('*', '').strip().lower()
        
        section_map = {
            'settings': 'settings',
            'setting': 'settings',
            'variables': 'variables',
            'variable': 'variables',
            'test cases': 'test_cases',
            'test case': 'test_cases',
            'keywords': 'keywords',
            'keyword': 'keywords',
            'tasks': 'test_cases',  # Tasks are treated like test cases
            'task': 'test_cases'
        }
        
        self.current_section = section_map.get(section_name)
    
    def _parse_item_header(self, line: str, line_num: int, robot_file: RobotFile) -> None:
        """Parse test case or keyword header."""
        name = line.strip()
        
        if self.current_section == 'test_cases':
            self.current_item = TestCase(name, line_num)
            self.current_item.file_path = robot_file.file_path
        elif self.current_section == 'keywords':
            self.current_item = Keyword(name, line_num)
            self.current_item.file_path = robot_file.file_path
    
    def _parse_settings_line(self, line: str, robot_file: RobotFile) -> None:
        """Parse settings section line."""
        line = line.strip()
        if not line:
            return
        
        # Split by multiple spaces or tabs
        parts = re.split(r'\s{2,}|\t+', line)
        if not parts:
            return
        
        setting = parts[0].lower()
        
        if setting == 'documentation':
            robot_file.documentation = ' '.join(parts[1:]) if len(parts) > 1 else ''
        elif setting == 'resource':
            if len(parts) > 1:
                robot_file.resources.append(parts[1])
        elif setting == 'library':
            if len(parts) > 1:
                robot_file.libraries.append(parts[1])
    
    def _parse_variables_line(self, line: str, robot_file: RobotFile) -> None:
        """Parse variables section line."""
        line = line.strip()
        if not line:
            return
        
        # Split by multiple spaces or tabs
        parts = re.split(r'\s{2,}|\t+', line)
        if len(parts) >= 2:
            var_name = parts[0]
            var_value = ' '.join(parts[1:])
            robot_file.variables[var_name] = var_value
    
    def _parse_test_case_line(self, line: str, test_case: TestCase) -> None:
        """Parse test case content line."""
        stripped = line.strip()
        if not stripped:
            return
        
        # Check for test case settings
        if stripped.lower().startswith('[documentation]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                test_case.documentation = ' '.join(parts[1:])
        elif stripped.lower().startswith('[tags]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                test_case.tags = [tag.strip() for tag in ' '.join(parts[1:]).split()]
        elif stripped.lower().startswith('[setup]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                test_case.setup = ' '.join(parts[1:])
        elif stripped.lower().startswith('[teardown]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                test_case.teardown = ' '.join(parts[1:])
        else:
            # Regular test step
            test_case.steps.append(stripped)
    
    def _parse_keyword_line(self, line: str, keyword: Keyword) -> None:
        """Parse keyword content line."""
        stripped = line.strip()
        if not stripped:
            return
        
        # Check for keyword settings
        if stripped.lower().startswith('[documentation]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                keyword.documentation = ' '.join(parts[1:])
        elif stripped.lower().startswith('[arguments]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                # Parse arguments
                args_text = ' '.join(parts[1:])
                keyword.arguments = [arg.strip() for arg in args_text.split() if arg.strip()]
        elif stripped.lower().startswith('[return]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                keyword.return_values = [ret.strip() for ret in ' '.join(parts[1:]).split() if ret.strip()]
        elif stripped.lower().startswith('[tags]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                keyword.tags = [tag.strip() for tag in ' '.join(parts[1:]).split()]
        elif stripped.lower().startswith('[timeout]'):
            parts = re.split(r'\s{2,}|\t+', stripped)
            if len(parts) > 1:
                keyword.timeout = ' '.join(parts[1:])
        else:
            # Regular keyword step
            keyword.steps.append(stripped)
    
    def _finalize_current_item(self, robot_file: RobotFile) -> None:
        """Finalize the current test case or keyword."""
        if self.current_item:
            if isinstance(self.current_item, TestCase):
                robot_file.test_cases.append(self.current_item)
            elif isinstance(self.current_item, Keyword):
                robot_file.keywords.append(self.current_item)
            self.current_item = None