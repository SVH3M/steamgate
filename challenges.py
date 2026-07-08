"""Challenge generation: math (5 categories x 3 difficulties) and logic
puzzles. Every problem is generated (no fixed bank), answers are typed —
never multiple choice. Answers are numeric; fractions like 17/6 accepted.
"""

import math
import random
import re
from fractions import Fraction

XP = {
    "math": {"easy": 20, "medium": 40, "hard": 70},
    "logic": {"easy": 30, "medium": 50, "hard": 90},
    "leetcode": {"Easy": 80, "Medium": 150, "Hard": 300},
    "bonus": 40,
}

DIFFICULTIES = ["easy", "medium", "hard"]


def pick_kind(weights):
    kinds = list(weights.keys())
    w = [max(0, int(weights[k])) for k in kinds]
    if sum(w) <= 0:
        return "math"
    return random.choices(kinds, weights=w)[0]


def check_numeric(user_input, answer):
    s = str(user_input).strip().replace(" ", "")
    if not s:
        return False
    try:
        if "/" in s:
            val = Fraction(s)
        elif re.fullmatch(r"-?\d+", s):
            val = Fraction(s)
        else:
            val = float(s)
    except (ValueError, ZeroDivisionError):
        return False
    return abs(float(val) - float(answer)) < 1e-6


def _r(lo, hi):
    return random.randint(lo, hi)

# ------------------------------------------------------------------- math --

def _arithmetic(d):
    if d == "easy":
        a, b, c = _r(2, 12), _r(2, 12), _r(2, 12)
        if random.random() < 0.5:
            return f"{a} + {b} × {c} = ?", Fraction(a + b * c)
        return f"{a} × {b} − {c} = ?", Fraction(a * b - c)
    if d == "medium":
        if random.random() < 0.5:
            p = random.choice([5, 10, 15, 20, 25, 40, 60, 75])
            n = _r(2, 30) * 20
            return f"What is {p}% of {n}?", Fraction(p * n, 100)
        a, b = _r(2, 9), _r(2, 9)
        return (f"Compute 1/{a} + 1/{b}.  (Answer as a fraction, e.g. 5/6.)",
                Fraction(1, a) + Fraction(1, b))
    # hard
    if random.random() < 0.5:
        a, b = _r(13, 49), _r(13, 49)
        return f"{a} × {b} = ?  (No calculator — that's the point.)", Fraction(a * b)
    n = _r(15, 40)
    return (f"What is the sum 1 + 2 + 3 + … + {n}?", Fraction(n * (n + 1), 2))


def _algebra(d):
    if d == "easy":
        x, a, b = _r(2, 12), _r(2, 9), _r(1, 20)
        return f"Solve for x:   {a}x + {b} = {a * x + b}", Fraction(x)
    if d == "medium":
        x, y = _r(1, 9), _r(1, 9)
        a1, b1, a2, b2 = _r(1, 5), _r(1, 5), _r(1, 5), _r(1, 5)
        while a1 * b2 == a2 * b1:  # ensure unique solution
            a2, b2 = _r(1, 5), _r(1, 6)
        c1, c2 = a1 * x + b1 * y, a2 * x + b2 * y
        return (f"Solve the system:\n{a1}x + {b1}y = {c1}\n{a2}x + {b2}y = {c2}\n\n"
                f"What is x + y?", Fraction(x + y))
    # hard
    p, q = _r(1, 9), _r(1, 9)
    while p == q:
        q = _r(1, 9)
    b, c = -(p + q), p * q
    bs = f"− {abs(b)}x" if b < 0 else f"+ {b}x"
    return (f"x² {bs} + {c} = 0\n\nWhat is the larger root?", Fraction(max(p, q)))


def _geometry(d):
    if d == "easy":
        w, h = _r(3, 20), _r(3, 20)
        if random.random() < 0.5:
            return f"A rectangle is {w} by {h}. What is its area?", Fraction(w * h)
        b, ht = _r(2, 15) * 2, _r(3, 15)
        return (f"A triangle has base {b} and height {ht}. What is its area?",
                Fraction(b * ht, 2))
    if d == "medium":
        k = _r(1, 4)
        a, b, c = random.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25)])
        return (f"A right triangle has legs {a * k} and {b * k}. "
                f"What is the hypotenuse?", Fraction(c * k))
    # hard
    kind = random.choice(["circle", "cylinder", "sphere"])
    if kind == "circle":
        r = _r(2, 12)
        return (f"A circle has radius {r}. Its area is k·π. What is k?",
                Fraction(r * r))
    if kind == "cylinder":
        r, h = _r(2, 8), _r(2, 12)
        return (f"A cylinder has radius {r} and height {h}. "
                f"Its volume is k·π. What is k?", Fraction(r * r * h))
    r = _r(2, 9)
    return (f"A sphere has radius {r}. Its volume is k·π. What is k?\n"
            f"(Fractions accepted.)", Fraction(4 * r ** 3, 3))


def _calculus(d):
    if d == "easy":
        if random.random() < 0.5:
            a, b, c, dd = (_r(1, 6) for _ in range(4))
            k = _r(1, 3)
            return (f"f(x) = {a}x³ + {b}x² + {c}x + {dd}\n\nFind f'({k}).",
                    Fraction(3 * a * k * k + 2 * b * k + c))
        a = _r(2, 9)
        return (f"Evaluate:  lim (x→{a})  (x² − {a * a}) / (x − {a})",
                Fraction(2 * a))
    if d == "medium":
        if random.random() < 0.5:
            a, b = _r(1, 4), _r(1, 5)
            n, k = _r(2, 4), _r(0, 2)
            return (f"f(x) = ({a}x + {b})^{n}\n\nFind f'({k}).",
                    Fraction(n * a * (a * k + b) ** (n - 1)))
        a, b, c, dd = (_r(1, 5) for _ in range(4))
        k = _r(0, 2)
        return (f"f(x) = ({a}x + {b})({c}x + {dd})\n\nFind f'({k}).",
                Fraction(a * (c * k + dd) + c * (a * k + b)))
    # hard
    if random.random() < 0.5:
        a, b, c = _r(1, 5), _r(1, 5), _r(0, 5)
        m = _r(1, 3)
        ans = Fraction(a * m ** 3, 3) + Fraction(b * m * m, 2) + Fraction(c * m)
        return (f"Evaluate:  ∫₀^{m} ({a}x² + {b}x + {c}) dx\n(Fractions accepted.)",
                ans)
    a, b = _r(1, 4), _r(1, 12)
    return (f"f(x) = {a}x² − {b}x + 3\n\nFind the x-coordinate where f'(x) = 0.\n"
            f"(Fractions accepted.)", Fraction(b, 2 * a))


def _linear_algebra(d):
    if d == "easy":
        u = [_r(-5, 5) for _ in range(3)]
        v = [_r(-5, 5) for _ in range(3)]
        dot = sum(a * b for a, b in zip(u, v))
        return (f"u = {tuple(u)},  v = {tuple(v)}\n\nCompute u · v.", Fraction(dot))
    if d == "medium":
        a, b, c, dd = (_r(-6, 6) for _ in range(4))
        return (f"A = [ {a}  {b} ]\n    [ {c}  {dd} ]\n\nCompute det(A).",
                Fraction(a * dd - b * c))
    # hard
    if random.random() < 0.5:
        A = [[_r(-4, 4) for _ in range(2)] for _ in range(2)]
        B = [[_r(-4, 4) for _ in range(2)] for _ in range(2)]
        e = A[0][0] * B[0][0] + A[0][1] * B[1][0]
        return (f"A = [ {A[0][0]}  {A[0][1]} ]     B = [ {B[0][0]}  {B[0][1]} ]\n"
                f"    [ {A[1][0]}  {A[1][1]} ]         [ {B[1][0]}  {B[1][1]} ]\n\n"
                f"What is entry (1,1) of A·B (top-left)?", Fraction(e))
    a, b, c, dd = (_r(-6, 6) for _ in range(4))
    return (f"A = [ {a}  {b} ]\n    [ {c}  {dd} ]\n\n"
            f"What is the product of the eigenvalues of A?\n"
            f"(Hint: you don't need to find them.)", Fraction(a * dd - b * c))


MATH_CATEGORIES = {
    "arithmetic": _arithmetic,
    "algebra": _algebra,
    "geometry": _geometry,
    "calculus": _calculus,
    "linear_algebra": _linear_algebra,
}

# ------------------------------------------------------------------ logic --

def _logic_easy():
    kind = random.choice(["seq_arith", "seq_square", "seq_double"])
    if kind == "seq_arith":
        a, step = _r(1, 15), _r(2, 9)
        seq = [a + i * step for i in range(5)]
        return (f"What number comes next?\n\n{', '.join(map(str, seq))}, …",
                Fraction(a + 5 * step))
    if kind == "seq_square":
        s = _r(1, 4)
        seq = [(s + i) ** 2 for i in range(5)]
        return (f"What number comes next?\n\n{', '.join(map(str, seq))}, …",
                Fraction((s + 5) ** 2))
    a = _r(2, 6)
    seq = [a * 2 ** i for i in range(5)]
    return (f"What number comes next?\n\n{', '.join(map(str, seq))}, …",
            Fraction(a * 32))


def _logic_medium():
    if random.random() < 0.5:
        x = _r(8, 25)          # younger age
        total = 3 * x
        return (f"Sam is twice as old as Ali. Their ages add up to {total}.\n"
                f"How old is Sam?", Fraction(2 * x))
    x, y = random.choice([(4, 12), (6, 12), (10, 15), (6, 10), (12, 20)])
    ans = Fraction(x * y, x + y)
    return (f"Pipe A fills a tank in {x} minutes; pipe B fills it in {y} minutes.\n"
            f"Running together, how many minutes to fill the tank?\n"
            f"(Fractions accepted.)", ans)


def _logic_hard():
    kind = random.choice(["handshake", "fib", "lcm"])
    if kind == "handshake":
        n = _r(8, 25)
        return (f"{n} people are at a party. Each person shakes hands with every\n"
                f"other person exactly once. How many handshakes happen?",
                Fraction(n * (n - 1), 2))
    if kind == "fib":
        a, b = _r(1, 5), _r(1, 5)
        seq = [a, b]
        for _ in range(4):
            seq.append(seq[-1] + seq[-2])
        return (f"What number comes next?\n\n{', '.join(map(str, seq))}, …",
                Fraction(seq[-1] + seq[-2]))
    a, b = random.choice([(6, 8), (9, 12), (8, 14), (10, 12), (12, 18)])
    return (f"What is the smallest positive number divisible by both {a} and {b}?",
            Fraction(math.lcm(a, b)))


LOGIC = {"easy": _logic_easy, "medium": _logic_medium, "hard": _logic_hard}

# --------------------------------------------------------------- generate --

def generate(kind, settings):
    """Returns a challenge dict (without the answer exposed)."""
    diff_setting = settings.get("math_difficulty", "mixed")
    difficulty = (random.choice(DIFFICULTIES)
                  if diff_setting == "mixed" else diff_setting)

    if kind == "math":
        cats = settings.get("math_categories") or list(MATH_CATEGORIES)
        cat = random.choice([c for c in cats if c in MATH_CATEGORIES]
                            or list(MATH_CATEGORIES))
        prompt, answer = MATH_CATEGORIES[cat](difficulty)
    elif kind == "logic":
        cat = "logic"
        prompt, answer = LOGIC[difficulty]()
    else:
        raise ValueError(kind)

    return {
        "kind": kind,
        "category": cat,
        "difficulty": difficulty,
        "prompt": prompt,
        "xp": XP[kind][difficulty],
        "_answer": answer,   # stripped before sending to UI
    }
