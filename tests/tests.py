"""Simple tests for the robot parser."""

import pytest
from robot_parser import RobotParser, RobotFile, TestCase, Keyword


def test_robot_file_creation():
    """Test basic RobotFile creation."""
    robot_file = RobotFile()
    assert robot_file.suite_name == ""
    assert robot_file.test_count() == 0
    assert robot_file.keyword_count() == 0
    assert not robot_file.has_tests()
    assert not robot_file.has_keywords()


def test_test_case_creation():
    """Test TestCase creation and methods."""
    test_case = TestCase("My Test")
    assert test_case.name == "My Test"
    
    test_case.add_step("Log    Hello World")
    test_case.add_tag("smoke")
    
    assert len(test_case.steps) == 1
    assert "smoke" in test_case.tags
    assert "Hello World" in test_case.get_code()


def test_keyword_creation():
    """Test Keyword creation and methods."""
    keyword = Keyword("My Keyword")
    assert keyword.name == "My Keyword"
    
    keyword.add_argument("${arg1}")
    keyword.add_step("Log    ${arg1}")
    
    assert len(keyword.arguments) == 1
    assert len(keyword.steps) == 1
    assert "${arg1}" in keyword.get_code()


def test_simple_parsing():
    """Test parsing simple robot content."""
    content = [
        "*** Test Cases ***",
        "Simple Test",
        "    Log    Hello",
        "",
        "*** Keywords ***", 
        "Simple Keyword",
        "    [Arguments]    ${message}",
        "    Log    ${message}",
    ]
    
    parser = RobotParser()
    robot_file = parser.parse_content(content)
    
    assert robot_file.test_count() == 1
    assert robot_file.keyword_count() == 1
    
    test = robot_file.get_test_case("Simple Test")
    assert test is not None
    assert len(test.steps) == 1
    
    keyword = robot_file.get_keyword("Simple Keyword")
    assert keyword is not None
    assert len(keyword.arguments) == 1
    assert len(keyword.steps) == 1
