import pytest
import os
from bracket_city_mcp.game import Game

# --- Path Setup ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ORIGINAL_GAME_JSON_PATH_CONFIG = os.path.join(BASE_DIR, "games", "json", "20250110.json")
if not os.path.exists(ORIGINAL_GAME_JSON_PATH_CONFIG):
    ORIGINAL_GAME_JSON_PATH_CONFIG = os.path.join("games", "json", "20250110.json")

VALID_GAME_JSON_PATH_CONFIG = os.path.join(BASE_DIR, "tests", "data", "valid_single_end_clue_game.json")
if not os.path.exists(VALID_GAME_JSON_PATH_CONFIG):
    VALID_GAME_JSON_PATH_CONFIG = os.path.join("tests", "data", "valid_single_end_clue_game.json")

# --- Pytest Fixtures ---

@pytest.fixture(scope="session")
def original_game_json_path() -> str:
    if not os.path.exists(ORIGINAL_GAME_JSON_PATH_CONFIG):
        pytest.skip(f"Original game file not found at {ORIGINAL_GAME_JSON_PATH_CONFIG}, skipping tests that use it.")
    return ORIGINAL_GAME_JSON_PATH_CONFIG

@pytest.fixture(scope="session")
def valid_game_json_path() -> str:
    if not os.path.exists(VALID_GAME_JSON_PATH_CONFIG):
        pytest.fail(f"Valid test game JSON file not found at: {VALID_GAME_JSON_PATH_CONFIG}")
    return VALID_GAME_JSON_PATH_CONFIG

@pytest.fixture
def valid_game(valid_game_json_path: str) -> Game:
    """Provides a fresh, valid Game instance for each test function."""
    return Game.from_json_file(valid_game_json_path)

# --- Test Functions ---

def test_game_loading_valid_json(valid_game: Game):
    assert isinstance(valid_game, Game)
    assert len(valid_game.clues) == 4, "Valid game should have 4 clues loaded."
    assert "#S1#" in valid_game.clues
    assert valid_game.clues["#S1#"].answer == "A1"

def test_loading_invalid_game_multiple_end_clues(): # Remove original_game_json_path fixture
    # Construct the path to the new test file relative to this test file's directory
    current_dir = os.path.dirname(os.path.abspath(__file__))
    invalid_game_path = os.path.join(current_dir, "data", "invalid_multiple_end_clues_game.json")

    # Ensure the new test file exists before running the test
    if not os.path.exists(invalid_game_path):
        pytest.fail(f"Test data file not found: {invalid_game_path}")

    with pytest.raises(ValueError, match=r"Game must have exactly one end clue\. Found 3 end clues: \['#END1#', '#END2#', '#END3#'\]"):
        Game.from_json_file(invalid_game_path)

def test_loading_game_no_end_clues_raises_error():
    invalid_data_no_end_circular = {
         "clues": {
            "#C1#": {"clue": "c1", "answer": "a1", "depends_on": ["#C2#"]},
            "#C2#": {"clue": "c2", "answer": "a2", "depends_on": ["#C1#"]}
        }
    }
    with pytest.raises(ValueError, match="Game must have exactly one end clue. Found 0 end clues"):
        Game(invalid_data_no_end_circular)

def test_initial_start_clues_valid_game(valid_game: Game):
    expected_start_clues = {"#S1#", "#S2#"}
    assert set(valid_game.start_clues) == expected_start_clues
    assert valid_game.active_clues == expected_start_clues

def test_initial_end_clue_valid_game(valid_game: Game):
    expected_end_clues = ["#E1#"]
    assert valid_game.end_clues == expected_end_clues

def test_answer_clue_correct_start_clue_valid_game(valid_game: Game):
    clue_id_to_answer = "#S1#"
    assert clue_id_to_answer in valid_game.active_clues

    result = valid_game.answer_clue(clue_id_to_answer, "A1")
    assert result
    assert valid_game.clues[clue_id_to_answer].completed
    assert clue_id_to_answer not in valid_game.active_clues
    assert "#M1#" in valid_game.active_clues

def test_answer_clue_incorrect_valid_game(valid_game: Game):
    clue_id_to_answer = "#S1#"
    assert clue_id_to_answer in valid_game.active_clues

    result = valid_game.answer_clue(clue_id_to_answer, "wrong answer")
    assert not result
    assert not valid_game.clues[clue_id_to_answer].completed
    assert clue_id_to_answer in valid_game.active_clues

def test_answer_clue_not_active_valid_game(valid_game: Game):
    clue_id_to_answer = "#M1#"
    assert clue_id_to_answer not in valid_game.active_clues

    result = valid_game.answer_clue(clue_id_to_answer, "A3")
    assert not result
    assert not valid_game.clues[clue_id_to_answer].completed

def test_answer_clue_non_existent_valid_game(valid_game: Game):
    result = valid_game.answer_clue("#NONEXISTENT#", "any answer")
    assert not result

def test_clue_reveal_logic_to_reach_end_clue_valid_game(valid_game: Game):
    game = valid_game # Use the fixture
    assert "#S1#" in game.active_clues
    assert "#S2#" in game.active_clues
    assert "#M1#" not in game.active_clues
    assert "#E1#" not in game.active_clues

    assert game.answer_clue("#S1#", "A1")
    assert "#M1#" in game.active_clues, "#M1# should be active after #S1#."
    assert "#E1#" not in game.active_clues

    assert game.answer_clue("#S2#", "A2")
    assert "#M1#" in game.active_clues
    assert "#E1#" not in game.active_clues, "#E1# should not be active yet, needs #M1#."

    assert game.answer_clue("#M1#", "A3")
    assert "#E1#" in game.active_clues, "#E1# should be active now."

    # End clue cannot be answered
    assert not game.answer_clue("#E1#", "A4")
    assert not game.clues["#E1#"].completed
    assert "#E1#" in game.active_clues
    # Game should be complete when all non-end clues are answered
    assert game.is_complete


def test_get_rendered_clue_text_valid_clue():
    game_data = {
        "clues": {
            "#C1#": {"clue": "Text C1", "answer": "Ans C1"},
            "#C2#": {"clue": "Text C2 uses #C1#", "answer": "Ans C2", "depends_on": ["#C1#"]},
            "#END#": {"clue": "End", "answer": "", "depends_on": ["#C2#"]}
        }
    }
    game = Game(game_data)

    assert game.get_rendered_clue_text("#C1#") == "Text C1"
    assert game.get_rendered_clue_text("#C2#") == "Text C2 uses [Text C1]"

    assert game.answer_clue("#C1#", "Ans C1")

    assert game.get_rendered_clue_text("#C1#") == "Ans C1"
    assert game.get_rendered_clue_text("#C2#") == "Text C2 uses Ans C1"

def test_get_rendered_clue_text_invalid_clue():
    game_data = {
        "clues": {
            "#C1#": {"clue": "Text C1", "answer": "Ans C1"},
            "#END#": {"clue": "End", "answer": "", "depends_on": ["#C1#"]}
        }
    }
    game = Game(game_data)
    with pytest.raises(ValueError, match="Clue ID '#NONEXISTENT#' not found in game."):
        game.get_rendered_clue_text("#NONEXISTENT#")

def test_get_rendered_game_text_simple_case_uncompleted():
    game_data = {
        "clues": {
            "#C1#": {"clue": "Text C1", "answer": "Ans C1"},
            "#END#": {"clue": "End clue depends on #C1#", "answer": "", "depends_on": ["#C1#"]}
        }
    }
    game = Game(game_data)
    assert game.get_rendered_game_text() == "End clue depends on [Text C1]"

def test_get_rendered_game_text_simple_case_dependency_completed():
    game_data = {
        "clues": {
            "#C1#": {"clue": "Text C1", "answer": "Ans C1"},
            "#END#": {"clue": "End clue depends on #C1#", "answer": "", "depends_on": ["#C1#"]}
        }
    }
    game = Game(game_data)
    game.answer_clue("#C1#", "Ans C1")
    assert game.get_rendered_game_text() == "End clue depends on Ans C1"

def test_get_rendered_game_text_end_clue_completed():
    # This test is no longer valid since end clues cannot have answers
    # Keeping it but modifying to show end clue text remains unchanged
    game_data = {
        "clues": {
            "#C1#": {"clue": "Text C1", "answer": "Ans C1"},
            "#END#": {"clue": "End clue depends on #C1#", "answer": "", "depends_on": ["#C1#"]}
        }
    }
    game = Game(game_data)
    game.answer_clue("#C1#", "Ans C1")
    # End clue cannot be answered, so its rendered text should be its clue text with resolved dependencies
    assert game.get_rendered_game_text() == "End clue depends on Ans C1"

def test_get_rendered_game_text_complex_dependencies():
    game_data = {
        "clues": {
            "#C1#": {"clue": "Text C1", "answer": "Ans C1"},
            "#C2#": {"clue": "Text C2 uses #C1#", "answer": "Ans C2", "depends_on": ["#C1#"]},
            "#END#": {"clue": "End clue uses #C2#", "answer": "", "depends_on": ["#C2#"]}
        }
    }
    game = Game(game_data)

    assert game.get_rendered_game_text() == "End clue uses [Text C2 uses [Text C1]]"

    game.answer_clue("#C1#", "Ans C1")
    assert game.get_rendered_game_text() == "End clue uses [Text C2 uses Ans C1]"

    game.answer_clue("#C2#", "Ans C2")
    assert game.get_rendered_game_text() == "End clue uses Ans C2"

    # End clue cannot be answered, text remains the same
    assert not game.answer_clue("#END#", "Any Answer")
    assert game.get_rendered_game_text() == "End clue uses Ans C2"

def test_incorrect_guesses_counter(valid_game: Game):
    """Test that incorrect guesses are properly counted."""
    assert valid_game.incorrect_guesses == 0

    # Make an incorrect guess on an active clue
    assert not valid_game.answer_clue("#S1#", "Wrong Answer")
    assert valid_game.incorrect_guesses == 1

    # Make another incorrect guess
    assert not valid_game.answer_clue("#S2#", "Also Wrong")
    assert valid_game.incorrect_guesses == 2

    # Correct answer should not increment the counter
    assert valid_game.answer_clue("#S1#", "A1")
    assert valid_game.incorrect_guesses == 2

    # M1 should now be active since S1 is completed
    assert "#M1#" in valid_game.active_clues

    # Trying to answer M1 with wrong answer should increment
    assert not valid_game.answer_clue("#M1#", "Wrong Answer")
    assert valid_game.incorrect_guesses == 3

    # Trying to answer a non-existent clue should not increment
    assert not valid_game.answer_clue("#FAKE#", "Whatever")
    assert valid_game.incorrect_guesses == 3

    # Trying to answer the end clue should not increment
    assert not valid_game.answer_clue("#E1#", "answer")
    assert valid_game.incorrect_guesses == 3

def test_is_complete_property(valid_game: Game):
    """Test that is_complete property works correctly."""
    # Initially, game should not be complete
    assert not valid_game.is_complete

    # Answer the first start clue
    assert valid_game.answer_clue("#S1#", "A1")
    assert not valid_game.is_complete

    # Answer the second start clue
    assert valid_game.answer_clue("#S2#", "A2")
    assert not valid_game.is_complete

    # Answer the middle clue - now all non-end clues are complete
    assert valid_game.answer_clue("#M1#", "A3")
    assert valid_game.is_complete

    # Attempting to answer the end clue should fail
    assert not valid_game.answer_clue("#E1#", "A4")
    assert valid_game.is_complete

def test_end_clue_cannot_be_answered(valid_game: Game):
    """Test that end clue cannot be answered whether active or not."""

    # End clue should not be answerable
    assert not valid_game.answer_clue("#E1#", "A4")
    assert not valid_game.clues["#E1#"].completed

    # Complete all prerequisites to make end clue active
    assert valid_game.answer_clue("#S1#", "A1")
    assert valid_game.answer_clue("#S2#", "A2")
    assert valid_game.answer_clue("#M1#", "A3")

    # End clue should be active now
    assert "#E1#" in valid_game.active_clues

    # But it should not be answerable
    assert not valid_game.answer_clue("#E1#", "A4")
    assert not valid_game.clues["#E1#"].completed

    # Game should still be complete (all non-end clues answered)
    assert valid_game.is_complete

def test_end_clue_with_answer_raises_error():
    """Test that a game with an end clue that has an answer raises an error."""
    game_data = {
        "clues": {
            "#C1#": {"clue": "Start", "answer": "A1", "depends_on": []},
            "#END#": {"clue": "End", "answer": "Should not have answer", "depends_on": ["#C1#"]}
        }
    }
    with pytest.raises(ValueError, match="End clue '#END#' must not have an answer value."):
        Game(game_data)

def test_end_clue_without_answer_is_valid():
    """Test that a game with an end clue without an answer is valid."""
    game_data = {
        "clues": {
            "#C1#": {"clue": "Start", "answer": "A1", "depends_on": []},
            "#END#": {"clue": "End", "answer": "", "depends_on": ["#C1#"]}
        }
    }
    # Should not raise an error
    game = Game(game_data)
    assert game.clues["#END#"].answer == ""

    # Complete the non-end clue
    assert game.answer_clue("#C1#", "A1")
    assert game.is_complete

def test_repeated_answer_on_same_clue(valid_game: Game):
    # Answer correct first time
    assert valid_game.answer_clue("#S1#", "A1")

    # Answer same question again should return False and not change the clue status
    assert not valid_game.answer_clue("#S1#", "A1")
    assert valid_game.clues["#S1#"].completed

    # Attempt to give wrong answer
    assert not valid_game.answer_clue("#S1#", "A3")
    # Should not increment incorrect guesses
    assert valid_game.incorrect_guesses == 0

def test_answer_clue_with_case_and_whitespace(valid_game: Game):
    # Test answers with different casing
    assert valid_game.answer_clue("#S1#", "a1")
    # The clue should now be completed
    assert valid_game.clues["#S1#"].completed

    # Test answers with trailing and leading whitespaces
    assert valid_game.answer_clue("#S2#", "  A2   ")
    assert valid_game.clues["#S2#"].completed

    # Test answers with lowercase and trailing and leading whitespaces
    assert valid_game.answer_clue("#M1#", "  a3 ")
    assert valid_game.clues["#M1#"].completed
