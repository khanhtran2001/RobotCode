"""Integration tests for the complete system."""
import pytest
from pathlib import Path
from robot_analyzer import KeywordAnalyzer, KeywordExplainerService

class TestIntegration:
    """Integration tests for the complete keyword analyzer system."""
    
    def test_complete_workflow(self, temp_dir):
        """Test the complete workflow from file analysis to LLM explanation."""
        # Create a comprehensive test suite
        main_content = """*** Settings ***
Documentation    Complete test suite
Library          SeleniumLibrary
Resource         page_objects.robot
Resource         common_keywords.robot

*** Variables ***
${URL}           https://example.com
${BROWSER}       chrome

*** Test Cases ***
Complete Login Test
    [Documentation]    Complete login workflow test
    [Tags]            smoke    login    regression
    [Setup]           Open Browser And Navigate
    Login With Valid User
    Verify Dashboard Is Displayed
    [Teardown]        Close Browser

Search And Verify Test
    [Documentation]    Search functionality test
    [Setup]           Open Browser And Navigate
    Search For Product    robot framework
    Verify Search Results Are Displayed
    Select First Result
    [Teardown]        Close Browser

*** Keywords ***
Login With Valid User
    [Documentation]    Login with predefined valid user
    Enter Username    ${VALID_USER}
    Enter Password    ${VALID_PASS}
    Click Login Button
    Wait For Dashboard

Verify Dashboard Is Displayed
    [Documentation]    Verify that dashboard is properly displayed
    Wait Until Element Is Visible    dashboard
    Page Should Contain    Welcome
    Element Should Be Visible    user_menu
"""
        
        page_objects_content = """*** Keywords ***
Enter Username
    [Documentation]    Enter username in login form
    [Arguments]       ${username}
    Input Text        username_field    ${username}

Enter Password
    [Documentation]    Enter password in login form
    [Arguments]       ${password}
    Input Text        password_field    ${password}

Click Login Button
    [Documentation]    Click the login button
    Click Button      login_button

Wait For Dashboard
    [Documentation]    Wait for dashboard to load
    Wait Until Element Is Visible    dashboard    timeout=10s

Search For Product
    [Documentation]    Search for a product
    [Arguments]       ${product_name}
    Input Text        search_field    ${product_name}
    Click Button      search_button

Verify Search Results Are Displayed
    [Documentation]    Verify search results are shown
    Wait Until Element Is Visible    search_results
    Page Should Contain    Results

Select First Result
    [Documentation]    Click on the first search result
    Click Element     xpath://div[@class='search-results']//a[1]
"""
        
        common_keywords_content = """*** Keywords ***
Open Browser And Navigate
    [Documentation]    Open browser and navigate to main page
    Open Browser      ${URL}    ${BROWSER}
    Maximize Browser Window
    Wait Until Page Contains    Login

Close Browser
    [Documentation]    Close the browser
    Close All Browsers
"""
        
        # Create test files
        temp_path = Path(temp_dir)
        
        main_file = temp_path / "main.robot"
        page_objects_file = temp_path / "page_objects.robot"
        common_file = temp_path / "common_keywords.robot"
        
        main_file.write_text(main_content)
        page_objects_file.write_text(page_objects_content)
        common_file.write_text(common_keywords_content)
        
        # Analyze the complete system
        analyzer = KeywordAnalyzer(debug=True)
        analyzer.analyze_file(str(main_file))
        
        # Test keyword discovery
        all_keywords = analyzer.registry.get_all_keyword_names()
        
        # Should find keywords from main file
        assert "Login With Valid User" in all_keywords
        assert "Verify Dashboard Is Displayed" in all_keywords
        
        # Should find keywords from resource files
        assert "Enter Username" in all_keywords
        assert "Enter Password" in all_keywords
        assert "Open Browser And Navigate" in all_keywords
        assert "Close Browser" in all_keywords
        
        # Test keyword information retrieval
        keyword_info = analyzer.get_keyword_info("Login With Valid User")
        assert keyword_info is not None
        assert keyword_info['documentation'] == "Login with predefined valid user"
        assert keyword_info['usage_count'] > 0
        
        # Test keyword dependencies
        dependencies = analyzer.get_keyword_dependencies("Login With Valid User")
        direct_deps = dependencies['direct_dependencies']
        
        # Should call Enter Username, Enter Password, Click Login Button, Wait For Dashboard
        assert any("Enter Username" in dep for dep in direct_deps)
        assert any("Enter Password" in dep for dep in direct_deps)
        assert any("Click Login Button" in dep for dep in direct_deps)
        assert any("Wait For Dashboard" in dep for dep in direct_deps)
        
        # Test LLM explainer service
        explainer = KeywordExplainerService(analyzer)
        
        # Test getting explanation context
        context = explainer.get_keyword_explanation_context("Login With Valid User")
        assert context is not None
        assert "Login With Valid User" in context
        assert "Login with predefined valid user" in context
        
        # Test formatted LLM prompt
        llm_prompt = explainer.format_for_llm_prompt(
            "Login With Valid User", 
            "How should I use this keyword in my tests?"
        )
        assert llm_prompt is not None
        assert "Login With Valid User" in llm_prompt
        assert "How should I use this keyword in my tests?" in llm_prompt
    
    def test_complex_resource_hierarchy(self, temp_dir):
        """Test complex resource file hierarchy."""
        # Create a complex resource hierarchy
        # main.robot -> level1.robot -> level2.robot -> level3.robot
        
        main_content = """*** Settings ***
Resource    level1.robot

*** Test Cases ***
Main Test
    Level 1 Keyword
"""
        
        level1_content = """*** Settings ***
Resource    level2.robot

*** Keywords ***
Level 1 Keyword
    [Documentation]    Keyword from level 1
    Log    Level 1
    Level 2 Keyword
"""
        
        level2_content = """*** Settings ***
Resource    level3.robot

*** Keywords ***
Level 2 Keyword
    [Documentation]    Keyword from level 2
    Log    Level 2
    Level 3 Keyword
"""
        
        level3_content = """*** Keywords ***
Level 3 Keyword
    [Documentation]    Keyword from level 3
    Log    Level 3
    Should Be True    True
"""
        
        # Create files
        temp_path = Path(temp_dir)
        
        main_file = temp_path / "main.robot"
        level1_file = temp_path / "level1.robot"
        level2_file = temp_path / "level2.robot"
        level3_file = temp_path / "level3.robot"
        
        main_file.write_text(main_content)
        level1_file.write_text(level1_content)
        level2_file.write_text(level2_content)
        level3_file.write_text(level3_content)
        
        # Analyze
        analyzer = KeywordAnalyzer(debug=True)
        analyzer.analyze_file(str(main_file))
        
        # Should find all keywords from all levels
        all_keywords = analyzer.registry.get_all_keyword_names()
        assert "Level 1 Keyword" in all_keywords
        assert "Level 2 Keyword" in all_keywords
        assert "Level 3 Keyword" in all_keywords
        
        # Test dependency chain
        deps = analyzer.get_keyword_dependencies("Level 1 Keyword")
        assert "Level 2 Keyword" in deps['direct_dependencies']
        
        deps = analyzer.get_keyword_dependencies("Level 2 Keyword")
        assert "Level 3 Keyword" in deps['direct_dependencies']
    
    def test_error_handling_and_recovery(self, temp_dir):
        """Test error handling and system recovery."""
        # Create files with various issues
        
        # Main file with missing resource
        main_with_missing_resource = """*** Settings ***
Resource    missing_resource.robot
Resource    existing_resource.robot

*** Test Cases ***
Test Case
    Existing Keyword
    Missing Keyword
"""
        
        # Valid resource file
        existing_resource = """*** Keywords ***
Existing Keyword
    [Documentation]    This keyword exists
    Log    Hello from existing keyword
"""
        
        # Create files
        temp_path = Path(temp_dir)
        main_file = temp_path / "main.robot"
        resource_file = temp_path / "existing_resource.robot"
        
        main_file.write_text(main_with_missing_resource)
        resource_file.write_text(existing_resource)
        
        # Analyze - should handle missing resource gracefully
        analyzer = KeywordAnalyzer(debug=True)
        analyzer.analyze_file(str(main_file))
        
        # Should still find existing keyword
        keyword_info = analyzer.get_keyword_info("Existing Keyword")
        assert keyword_info is not None
        
        # Should handle missing keyword gracefully
        missing_info = analyzer.get_keyword_info("Missing Keyword")
        assert missing_info is None
        
        # Should provide suggestions for missing keyword
        suggestions = analyzer.get_keyword_suggestions("Missing Keyword")
        assert len(suggestions) > 0  # Should suggest similar keywords