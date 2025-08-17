import tempfile
from pathlib import Path

from robot_analyzer import (
    KeywordAnalyzer,
    KeywordExplainerService,
    RobotParserError,
)

MAIN_SUITE = """*** Settings ***
Documentation    Demo suite for KeywordExplainerService
Resource         keywords.robot

*** Variables ***
${URL}           https://example.com
${BROWSER}       chrome

*** Test Cases ***
Login Flow
    [Documentation]    Test user login
    Open Browser      ${URL}    ${BROWSER}
    Login With Valid Credentials    demo_user    secret
    Verify Page Title    Welcome
"""

RESOURCE_KEYWORDS = """*** Keywords ***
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

Open Browser
    [Documentation]    Open target URL in chosen browser
    [Arguments]       ${url}    ${browser}
    Log To Console    Opening ${url} with ${browser}
"""

def write_demo_files(base_dir: Path) -> Path:
    base_dir.mkdir(parents=True, exist_ok=True)
    (base_dir / "main.robot").write_text(MAIN_SUITE, encoding="utf-8")
    (base_dir / "keywords.robot").write_text(RESOURCE_KEYWORDS, encoding="utf-8")
    return base_dir / "main.robot"

def main():
    # 1) Create demo files in a temp directory
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        main_file = write_demo_files(tmp_path)

        # 2) Analyze the suite (handles resources automatically)
        analyzer = KeywordAnalyzer(debug=True)
        try:
            analyzer.analyze_file(str(main_file))
        except RobotParserError as e:
            print(f"Failed to analyze files: {e}")
            return

        # 3) Create the explainer
        explainer = KeywordExplainerService(analyzer)

        # 4) Pick a keyword to explain (case/space variations are ok)
        target_keyword = "login_with_valid_credentials"

        # 5) Get rich keyword info
        info = analyzer.get_keyword_info(target_keyword)
        if not info:
            print("Keyword not found. Suggestions:", analyzer.get_keyword_suggestions(target_keyword))
            return

        print("\n=== BASIC KEYWORD INFO ===")
        print(f"Name: {info['name']}")
        print(f"Signature: {info['signature']}")
        print(f"Documentation: {info['documentation']}")
        print(f"Defined in: {info['file_path']}:{info['line_number']}")
        print(f"Used {info['usage_count']} time(s)")

        # 6) LLM-ready context (concise, structured)
        print("\n=== LLM CONTEXT ===")
        context = explainer.get_keyword_explanation_context(target_keyword)
        print(context)

        # 7) LLM prompt (ready to send to a model)
        print("\n=== LLM PROMPT ===")
        prompt = explainer.format_for_llm_prompt(
            target_keyword,
            "How should I use this keyword safely in login flows?"
        )
        print(prompt)

        # 8) Generated documentation (Markdown)
        print("\n=== GENERATED DOCS (Markdown) ===")
        docs = explainer.generate_keyword_documentation(target_keyword)
        print(docs)

        # 9) Usage pattern analysis (where/with what args it’s used)
        print("\n=== USAGE PATTERN ANALYSIS ===")
        patterns = explainer.get_usage_pattern_analysis(target_keyword)
        print(f"Total usage: {patterns['total_usage_count']}")
        print("Most common args:", patterns["most_common_arguments"])
        print("Primary files:", patterns["primary_usage_files"])

        # 10) Fuzzy search and suggestions (handles typos)
        print("\n=== FUZZY SEARCH & SUGGESTIONS ===")
        fuzzy = analyzer.search_keywords_fuzzy("Login With Valid Credntials")
        print("Fuzzy matches:", fuzzy)
        sugg = analyzer.get_keyword_suggestions("Login With Valid Credntials")
        print("Suggestions:", sugg)

        # 11) Dependencies (what it calls / who calls it)
        print("\n=== DEPENDENCIES ===")
        deps = analyzer.get_keyword_dependencies(target_keyword)
        print("Direct calls:", deps.get("direct_dependencies", []))
        print("Called by:", deps.get("reverse_dependencies", []))

if __name__ == "__main__":
    main()