"""Tests for KeywordAnalyzer."""
import pytest
from pathlib import Path
from robot_analyzer import KeywordAnalyzer
from conftest import create_test_files

class TestKeywordAnalyzer:
    """Test KeywordAnalyzer functionality."""
    
    def test_analyze_single_file(self, temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b):
        """Test analyzing a single robot file."""
        files = create_test_files(temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b)
        
        analyzer = KeywordAnalyzer(debug=True)
        analyzer.analyze_file(files['main'])
        
        # Check that keywords were registered
        all_keywords = analyzer.registry.get_all_keyword_names()
        assert len(all_keywords) > 0
        
        # Check specific keywords
        login_keyword = analyzer.get_keyword_info("Login With Valid Credentials")
        assert login_keyword is not None
        assert login_keyword['name'] == "Login With Valid Credentials"
        assert len(login_keyword['arguments']) == 2  # username, password
    
    def test_flexible_keyword_matching(self, temp_dir, sample_robot_content, 
                                     keywords_resource_content, circular_resource_a, 
                                     circular_resource_b):
        """Test flexible keyword matching with different naming conventions."""
        files = create_test_files(temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b)
        
        analyzer = KeywordAnalyzer()
        analyzer.analyze_file(files['main'])
        
        # All these variations should find the same keyword
        variations = [
            "Login With Valid Credentials",
            "login with valid credentials",
            "LOGIN WITH VALID CREDENTIALS",
            "login_with_valid_credentials",
            "Login_With_Valid_Credentials",
            "login  with  valid  credentials"
        ]
        
        for variation in variations:
            keyword_info = analyzer.get_keyword_info(variation)
            assert keyword_info is not None
            assert keyword_info['name'] == "Login With Valid Credentials"
    
    def test_fuzzy_keyword_search(self, temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b):
        """Test fuzzy keyword search for typos."""
        files = create_test_files(temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b)
        
        analyzer = KeywordAnalyzer()
        analyzer.analyze_file(files['main'])
        
        # Test fuzzy search
        fuzzy_matches = analyzer.search_keywords_fuzzy("Login With Valid Cred")
        assert len(fuzzy_matches) > 0
        assert "Login With Valid Credentials" in fuzzy_matches
        
        # Test suggestions
        suggestions = analyzer.get_keyword_suggestions("Verfy Page Title")
        assert len(suggestions) > 0
        assert "Verify Page Title" in suggestions
    
    def test_keyword_usage_tracking(self, temp_dir, sample_robot_content, 
                                  keywords_resource_content, circular_resource_a, 
                                  circular_resource_b):
        """Test keyword usage tracking."""
        files = create_test_files(temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b)
        
        analyzer = KeywordAnalyzer()
        analyzer.analyze_file(files['main'])
        
        # Check keyword usage
        keyword_info = analyzer.get_keyword_info("Login With Valid Credentials")
        assert keyword_info is not None
        assert keyword_info['usage_count'] > 0
        
        # Check usage examples
        usage_examples = keyword_info['usage_examples']
        assert len(usage_examples) > 0
        
        # Should be used in Login Test
        test_case_usage = [u for u in usage_examples if u['location_type'] == 'test_case']
        assert len(test_case_usage) > 0
        assert any(u['location_name'] == 'Login Test' for u in test_case_usage)
    
    def test_keyword_dependencies(self, temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b):
        """Test keyword dependency analysis."""
        files = create_test_files(temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b)
        
        analyzer = KeywordAnalyzer()
        analyzer.analyze_file(files['main'])
        
        # Test dependencies for Login With Valid Credentials
        deps = analyzer.get_keyword_dependencies("Login With Valid Credentials")
        assert 'direct_dependencies' in deps
        assert 'reverse_dependencies' in deps
        
        # Should call Input Text, Click Button
        direct_deps = deps['direct_dependencies']
        assert any("Input Text" in dep for dep in direct_deps)
        assert any("Click Button" in dep for dep in direct_deps)
    
    def test_unused_keywords(self, temp_dir):
        """Test finding unused keywords."""
        # Create content with unused keyword
        content_with_unused = """*** Keywords ***
Used Keyword
    Log    This keyword is used

Unused Keyword
    Log    This keyword is never used

*** Test Cases ***
Test Case
    Used Keyword
"""
        
        temp_path = Path(temp_dir)
        test_file = temp_path / "test.robot"
        test_file.write_text(content_with_unused)
        
        analyzer = KeywordAnalyzer()
        analyzer.analyze_file(str(test_file))
        
        unused = analyzer.get_unused_keywords()
        assert "Unused Keyword" in unused
        assert "Used Keyword" not in unused
    
    def test_search_functionality(self, temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b):
        """Test keyword search functionality."""
        files = create_test_files(temp_dir, sample_robot_content, 
                                keywords_resource_content, circular_resource_a, 
                                circular_resource_b)
        
        analyzer = KeywordAnalyzer()
        analyzer.analyze_file(files['main'])
        
        # Search for keywords containing "login"
        results = analyzer.search_keywords("login")
        assert len(results) > 0
        assert any("Login" in result for result in results)
        
        # Search for keywords containing "verify"
        results = analyzer.search_keywords("verify")
        assert len(results) > 0
        assert any("Verify" in result for result in results)