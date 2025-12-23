"""
Problem definitions for Lightning Duel mode
"""
from typing import Dict, List
from dataclasses import dataclass
import random


@dataclass
class Problem:
    problem_id: str
    title: str
    description: str
    examples: List[Dict[str, str]]
    python_template: str
    java_template: str


# Sample micro-problems for MVP
PROBLEMS: Dict[str, Problem] = {
    "sum_two": Problem(
        problem_id="sum_two",
        title="Sum Two Numbers",
        description="Write a function that takes two integers and returns their sum.",
        examples=[
            {"input": "a=2, b=3", "output": "5"},
            {"input": "a=-1, b=1", "output": "0"},
        ],
        python_template='''def sum_two(a: int, b: int) -> int:
    # Write your code here
    pass
''',
        java_template='''public class Solution {
    public static int sumTwo(int a, int b) {
        // Write your code here
        return 0;
    }
}
''',
    ),
    "reverse_string": Problem(
        problem_id="reverse_string",
        title="Reverse String",
        description="Write a function that reverses a given string.",
        examples=[
            {"input": "s='hello'", "output": "'olleh'"},
            {"input": "s='abc'", "output": "'cba'"},
        ],
        python_template='''def reverse_string(s: str) -> str:
    # Write your code here
    pass
''',
        java_template='''public class Solution {
    public static String reverseString(String s) {
        // Write your code here
        return "";
    }
}
''',
    ),
    "is_even": Problem(
        problem_id="is_even",
        title="Is Even",
        description="Write a function that returns True if a number is even, False otherwise.",
        examples=[
            {"input": "n=4", "output": "True"},
            {"input": "n=7", "output": "False"},
        ],
        python_template='''def is_even(n: int) -> bool:
    # Write your code here
    pass
''',
        java_template='''public class Solution {
    public static boolean isEven(int n) {
        // Write your code here
        return false;
    }
}
''',
    ),
    "max_of_three": Problem(
        problem_id="max_of_three",
        title="Maximum of Three",
        description="Write a function that returns the maximum of three integers.",
        examples=[
            {"input": "a=1, b=5, c=3", "output": "5"},
            {"input": "a=10, b=2, c=8", "output": "10"},
        ],
        python_template='''def max_of_three(a: int, b: int, c: int) -> int:
    # Write your code here
    pass
''',
        java_template='''public class Solution {
    public static int maxOfThree(int a, int b, int c) {
        // Write your code here
        return 0;
    }
}
''',
    ),
    "count_vowels": Problem(
        problem_id="count_vowels",
        title="Count Vowels",
        description="Write a function that counts the number of vowels (a, e, i, o, u) in a string.",
        examples=[
            {"input": "s='hello'", "output": "2"},
            {"input": "s='aeiou'", "output": "5"},
        ],
        python_template='''def count_vowels(s: str) -> int:
    # Write your code here
    pass
''',
        java_template='''public class Solution {
    public static int countVowels(String s) {
        // Write your code here
        return 0;
    }
}
''',
    ),
}


def get_random_problem() -> Problem:
    """Get a random problem for a match"""
    return random.choice(list(PROBLEMS.values()))


def get_problem(problem_id: str) -> Problem | None:
    """Get a specific problem by ID"""
    return PROBLEMS.get(problem_id)


def get_template(problem: Problem, language: str) -> str:
    """Get the code template for a problem in the given language"""
    if language.lower() == "python":
        return problem.python_template
    elif language.lower() == "java":
        return problem.java_template
    return problem.python_template


def stub_judge(code: str) -> str:
    """
    Stub judge for MVP - accepts any non-empty code
    Will be replaced with real Docker-based judge later
    """
    if code and code.strip() and len(code.strip()) > 10:
        return "ACCEPTED"
    return "REJECTED"
