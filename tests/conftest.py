"""Pytest configuration and fixtures."""
import pytest
import tempfile
import shutil
from pathlib import Path
from robot_analyzer import KeywordAnalyzer, RobotParser, KeywordRegistry

@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    temp_path = tempfile.mkdtemp()
    yield temp_path
    shutil.rmtree(temp_path)

@pytest.fixture
def parser():
    """Create a RobotParser instance."""
    return RobotParser()

@pytest.fixture
def registry():
    """Create a KeywordRegistry instance."""
    return KeywordRegistry()

@pytest.fixture
def analyzer():
    """Create a KeywordAnalyzer instance."""
    return KeywordAnalyzer(debug=True)

@pytest.fixture
def sample_robot_content():
    """Sample robot framework content."""
    return """*** Settings ***
Documentation    Sample test suite
Library          SeleniumLibrary
Resource         keywords.robot

*** Variables ***
${URL}           https://example.com
${BROWSER}       chrome

*** Test Cases ***
Login Test
    [Documentation]    Test user login
    [Tags]            smoke    login
    Open Browser      ${URL}    ${BROWSER}
    Login With Valid Credentials    testuser    testpass
    Verify Page Title    Welcome Page

Search Test
    [Documentation]    Test search functionality
    Search For Item    robot framework
    Verify Search Results

*** Keywords ***
Login With Valid Credentials
    [Documentation]    Login using valid credentials
    [Arguments]       ${username}    ${password}
    Input Text        username    ${username}
    Input Text        password    ${password}
    Click Button      login

Verify Page Title
    [Documentation]    Verify the page title
    [Arguments]       ${expected_title}
    ${title}=         Get Title
    Should Be Equal   ${title}    ${expected_title}
"""

@pytest.fixture
def keywords_resource_content():
    """Keywords resource file content."""
    return """*** Keywords ***
Search For Item
    [Documentation]    Search for an item
    [Arguments]       ${search_term}
    Input Text        search_field    ${search_term}
    Click Button      search_button
    Wait Until Page Contains    Results

Verify Search Results
    [Documentation]    Verify search results are displayed
    Page Should Contain    Results
    Element Should Be Visible    results_list

Common Setup
    [Documentation]    Common setup steps
    Open Browser      ${URL}    ${BROWSER}
    Maximize Browser Window
"""

@pytest.fixture
def circular_resource_a():
    """Circular dependency resource A."""
    return """*** Settings ***
Resource    circular_b.robot

*** Keywords ***
Keyword From A
    [Documentation]    Keyword from resource A
    Log    This is from A
    Keyword From B
"""

@pytest.fixture
def circular_resource_b():
    """Circular dependency resource B."""
    return """*** Settings ***
Resource    circular_a.robot

*** Keywords ***
Keyword From B
    [Documentation]    Keyword from resource B
    Log    This is from B
    Keyword From A
"""

def create_test_files(temp_dir, sample_robot_content, keywords_resource_content, 
                     circular_resource_a, circular_resource_b):
    """Create test robot files in temporary directory."""
    temp_path = Path(temp_dir)
    
    # Main robot file
    main_file = temp_path / "main.robot"
    main_file.write_text(sample_robot_content)
    
    # Keywords resource file
    keywords_file = temp_path / "keywords.robot"
    keywords_file.write_text(keywords_resource_content)
    
    # Create resources directory
    resources_dir = temp_path / "resources"
    resources_dir.mkdir()
    
    # Circular dependency files
    circular_a = resources_dir / "circular_a.robot"
    circular_a.write_text(circular_resource_a)
    
    circular_b = resources_dir / "circular_b.robot"
    circular_b.write_text(circular_resource_b)
    
    return {
        'main': str(main_file),
        'keywords': str(keywords_file),
        'circular_a': str(circular_a),
        'circular_b': str(circular_b)
    }