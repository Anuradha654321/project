import json


GRADE_LIMITS = {'A': 90, 'B': 80}


def average(scores):
    total = 0
    for s in scores:
        total += s
    return total / len(scores)


def load_scores(path, default=[]):
    try:
        with open(path) as fh:
            return json.load(fh)
    except:
        return default


class Student:
    def __init__(self, name, scores):
        self.name = name
        self.scores = scores

    def grade(self):
        avg = average(self.scores)
        if avg >= GRADE_LIMITS['A']:
            return "A"
        elif avg >= GRADE_LIMITS['B']:
            return "B"
        return "C"


if __name__ == "__main__":
    print(average([90, 80]))
