"""Tests for models and keyword normalization."""
import pytest
from robot_analyzer.models import normalize_keyword_name, Keyword, TestCase, RobotFile

class TestKeywordNormalization:
    """Test keyword name normalization according to Robot Framework rules."""
    
    @pytest.mark.parametrize("input_name,expected", [
        ("Login With Valid Credentials", "login with valid credentials"),
        ("LOGIN WITH VALID CREDENTIALS", "login with valid credentials"),
        ("login_with_valid_credentials", "login with valid credentials"),
        ("Login_With_Valid_Credentials", "login with valid credentials"),
        ("LoginWithValidCredentials", "loginwithvalidcredentials"),
        ("  Login   With   Valid   Credentials  ", "login with valid credentials"),
        ("Login\t\tWith\tValid\tCredentials", "login with valid credentials"),
        ("", ""),
        ("Single", "single"),
        ("UPPER_CASE_WITH_UNDERSCORES", "upper case with underscores"),
    ])
    def test_normalize_keyword_name(self, input_name, expected):
        """Test keyword name normalization."""
        assert normalize_keyword_name(input_name) == expected
    
    def test_normalize_keyword_name_none(self):
        """Test normalization with None input."""
        assert normalize_keyword_name(None) == ""

class TestKeyword:
    """Test Keyword model functionality."""
    
    def test_keyword_creation(self):
        """Test basic keyword creation."""
        keyword = Keyword("Login With Valid Credentials", 10)
        assert keyword.name == "Login With Valid Credentials"
        assert keyword.normalized_name == "login with valid credentials"
        assert keyword.line_number == 10
        assert keyword.keyword_type == "user"
        assert len(keyword.arguments) == 0
        assert len(keyword.steps) == 0
    
    def test_keyword_add_usage(self):
        """Test adding usage to keyword."""
        from robot_analyzer.models import KeywordUsage
        
        keyword = Keyword("Test Keyword")
        usage = KeywordUsage("test_case", "Login Test", "/path/to/file.robot", 20)
        
        keyword.add_usage(usage)
        assert len(keyword.used_in) == 1
        assert keyword.used_in[0].location_name == "Login Test"
    
    def test_keyword_extract_called_keywords(self):
        """Test extraction of called keywords from steps."""
        keyword = Keyword("Main Keyword")
        keyword.steps = [
            "Open Browser    ${URL}    ${BROWSER}",
            "Login With Valid Credentials    user    pass",
            "Verify Page Title    Welcome",
            "${result}=    Get Title",
            "Should Be Equal    ${result}    Welcome"
        ]
        
        keyword.extract_called_keywords()
        
        # Should find these keywords (normalized)
        expected_calls = {
            normalize_keyword_name("Open Browser"),
            normalize_keyword_name("Login With Valid Credentials"),
            normalize_keyword_name("Verify Page Title"),
            normalize_keyword_name("Get Title"),
            normalize_keyword_name("Should Be Equal")
        }
        
        assert keyword.calls_keywords == expected_calls
    
    def test_keyword_signature(self):
        """Test keyword signature generation."""
        keyword = Keyword("Test Keyword")
        assert keyword.get_signature() == "Test Keyword"
        
        keyword.arguments = ["${arg1}", "${arg2}"]
        assert keyword.get_signature() == "Test Keyword(${arg1}, ${arg2})"

class TestTestCase:
    """Test TestCase model functionality."""
    
    def test_test_case_creation(self):
        """Test basic test case creation."""
        test_case = TestCase("Login Test", 15)
        assert test_case.name == "Login Test"
        assert test_case.line_number == 15
        assert len(test_case.steps) == 0
        assert len(test_case.keywords_used) == 0
    
    def test_extract_used_keywords(self):
        """Test extraction of used keywords from test steps."""
        test_case = TestCase("Login Test")
        test_case.steps = [
            "Open Browser    ${URL}    chrome",
            "Login With Valid Credentials    testuser    testpass",
            "Page Should Contain    Welcome"
        ]
        test_case.setup = "Common Setup"
        test_case.teardown = "Close Browser"
        
        test_case.extract_used_keywords()
        
        expected_keywords = {
            normalize_keyword_name("Open Browser"),
            normalize_keyword_name("Login With Valid Credentials"),
            normalize_keyword_name("Page Should Contain"),
            normalize_keyword_name("Common Setup"),
            normalize_keyword_name("Close Browser")
        }
        
        assert test_case.keywords_used == expected_keywords

class TestRobotFile:
    """Test RobotFile model functionality."""
    
    def test_robot_file_creation(self):
        """Test basic robot file creation."""
        robot_file = RobotFile("/path/to/test.robot")
        assert robot_file.file_path == "/path/to/test.robot"
        assert robot_file.suite_name == "test"
        assert robot_file.test_count() == 0
        assert robot_file.keyword_count() == 0
        assert not robot_file.has_tests()
        assert not robot_file.has_keywords()
    
    def test_robot_file_with_content(self):
        """Test robot file with test cases and keywords."""
        robot_file = RobotFile("/path/to/test.robot")
        
        # Add test case
        test_case = TestCase("Sample Test")
        robot_file.test_cases.append(test_case)
        
        # Add keyword
        keyword = Keyword("Sample Keyword")
        robot_file.keywords.append(keyword)
        
        assert robot_file.test_count() == 1
        assert robot_file.keyword_count() == 1
        assert robot_file.has_tests()
        assert robot_file.has_keywords()