import sys
import copy
from crossword import *


class CrosswordCreator:

    def __init__(self, crossword):
        """
        Create new CSP crossword generate.
        """
        self.crossword = crossword
        self.domains = {
            var: self.crossword.words.copy() for var in self.crossword.variables
        }

    def letter_grid(self, assignment):
        """
        Return 2D array representing a given assignment.
        """
        letters = [
            [None for _ in range(self.crossword.width)]
            for _ in range(self.crossword.height)
        ]
        for variable, word in assignment.items():
            direction = variable.direction
            for k in range(len(word)):
                i = variable.i + (k if direction == Variable.DOWN else 0)
                j = variable.j + (k if direction == Variable.ACROSS else 0)
                letters[i][j] = word[k]
        return letters

    def print(self, assignment):
        """
        Print crossword assignment to the terminal.
        """
        letters = self.letter_grid(assignment)
        for i in range(self.crossword.height):
            for j in range(self.crossword.width):
                if self.crossword.structure[i][j]:
                    print(letters[i][j] or " ", end="")
                else:
                    print("█", end="")
            print()

    def save(self, assignment, filename):
        """
        Save crossword assignment to an image file.
        """
        from PIL import Image, ImageDraw, ImageFont

        cell_size = 100
        cell_border = 2
        interior_size = cell_size - 2 * cell_border
        letters = self.letter_grid(assignment)

        # Create a blank canvas
        img = Image.new(
            "RGBA",
            (self.crossword.width * cell_size, self.crossword.height * cell_size),
            "black",
        )
        font = ImageFont.truetype("assets/fonts/OpenSans-Regular.ttf", 80)
        draw = ImageDraw.Draw(img)

        for i in range(self.crossword.height):
            for j in range(self.crossword.width):

                rect = [
                    (j * cell_size + cell_border, i * cell_size + cell_border),
                    (
                        (j + 1) * cell_size - cell_border,
                        (i + 1) * cell_size - cell_border,
                    ),
                ]
                if self.crossword.structure[i][j]:
                    draw.rectangle(rect, fill="white")
                    if letters[i][j]:
                        _, _, w, h = draw.textbbox((0, 0), letters[i][j], font=font)
                        draw.text(
                            (
                                rect[0][0] + ((interior_size - w) / 2),
                                rect[0][1] + ((interior_size - h) / 2) - 10,
                            ),
                            letters[i][j],
                            fill="black",
                            font=font,
                        )

        img.save(filename)

    def solve(self):
        """
        Enforce node and arc consistency, and then solve the CSP.
        """
        self.enforce_node_consistency()
        self.ac3()
        return self.backtrack(dict())

    def enforce_node_consistency(self):
        """
        Update `self.domains` such that each variable is node-consistent.
        (Remove any values that are inconsistent with a variable's unary
         constraints; in this case, the length of the word.)
        """
        for var in self.domains.keys():
            for word in list(self.domains[var]):
                if len(word) != var.length:
                    self.domains[var].remove(word)

    def revise(self, x, y):
        """
        Make variable `x` arc consistent with variable `y`.
        To do so, remove values from `self.domains[x]` for which there is no
        possible corresponding value for `y` in `self.domains[y]`.

        Return True if a revision was made to the domain of `x`; return
        False if no revision was made.
        """
        revised = False
        # First check if there is a initial overlap if not then we have nothing to do
        overlap = self.crossword.overlaps[x, y]
        if overlap is None:
            return False

        # if there is overlap then find the overlap and remove it
        i, j = overlap  # overlap is not None if overlap exists
        for x_value in set(self.domains[x]):
            if not any(x_value[i] == y_value[j] for y_value in self.domains[y]):
                self.domains[x].remove(x_value)
                revised = True

        return revised

    def ac3(self, arcs=None):
        """
        Update `self.domains` such that each variable is arc consistent.
        If `arcs` is None, begin with initial list of all arcs in the problem.
        Otherwise, use `arcs` as the initial list of arcs to make consistent.

        Return True if arc consistency is enforced and no domains are empty;
        return False if one or more domains end up empty.
        """

        if arcs is None:
            arc_queue = self.all_arcs()
        else:
            arc_queue = arcs

        while arc_queue:
            x, y = arc_queue[0]
            arc_queue.pop(0)
            if self.revise(x, y):
                if len(self.domains[x]) == 0:
                    return False
                x_neighbors = self.crossword.neighbors(x)
                x_neighbors_minus_y = [z for z in x_neighbors if z != y]
                for z in x_neighbors_minus_y:
                    arc_queue.append((z, x))
        return True

    def assignment_complete(self, assignment):
        """
        Return True if `assignment` is complete (i.e., assigns a value to each
        crossword variable); return False otherwise.
        """
        # All of the variables in the crossword
        all_variables = self.crossword.variables

        # Check to see if all the variables are the keys in the assignment dictionary
        all_variables_are_keys = (
            True if set(all_variables) == set(assignment.keys()) else False
        )
        # Check to see if all the values in the assignment dictionary are not none
        all_values_are_not_none = (
            True if None not in set(assignment.values()) else False
        )

        return all_variables_are_keys and all_values_are_not_none

    def consistent(self, assignment):
        """
        Return True if `assignment` is consistent (i.e., words fit in crossword
        puzzle without conflicting characters); return False otherwise.

        constraints: Variable value's len and variables length must be equal, value must not repeat, two variables must not take the sameplace
        """
        # check for variable and words length
        variable_and_word_length_euqal = True

        for var, value in assignment.items():
            if len(value) != var.length:
                variable_and_word_length_euqal = False
                break

        # check for repeating value
        no_repeating_value = (
            True if len(set(assignment.values())) == len(assignment.values()) else False
        )

        # check for neighbours taking the sameplace
        inconsistant_character = False
        variables = assignment.keys()
        for x in variables:
            for y in variables:
                if x != y:
                    overlap = self.crossword.overlaps[x, y]
                    if overlap is not None:
                        i, j = overlap
                        if assignment[x][i] != assignment[y][j]:
                            inconsistant_character = True
                            break
            if inconsistant_character:
                break

        return (
            variable_and_word_length_euqal
            and no_repeating_value
            and not inconsistant_character
        )

    def order_domain_values(self, var, assignment):
        """
        Return a list of values in the domain of `var`, in order by
        the number of values they rule out for neighboring variables.
        The first value in the list, for example, should be the one
        that rules out the fewest values among the neighbors of `var`.
        """
        # TODO: optimize this
        return self.domains[var]

    def select_unassigned_variable(self, assignment):
        """
        Return an unassigned variable not already part of `assignment`.
        Choose the variable with the minimum number of remaining values
        in its domain. If there is a tie, choose the variable with the highest
        degree. If there is a tie, any of the tied variables are acceptable
        return values.
        """
        unassigned = [x for x in self.crossword.variables if x not in assignment.keys()]
        variable_domains_count = dict()
        for variable in unassigned:
            variable_domains_count[variable] = len(self.domains[variable])

        # sort it according to the count of the number of domains
        unassigned = [
            k
            for k, _ in sorted(
                variable_domains_count.items(), key=lambda tuple: tuple[1]
            )
        ]

        # TODO: Choose with the heighest degree
        if unassigned:
            return unassigned[0]

    def backtrack(self, assignment):
        """
        Using Backtracking Search, take as input a partial assignment for the
        crossword and return a complete assignment if possible to do so.

        `assignment` is a mapping from variables (keys) to words (values).

        If no assignment is possible, return None.
        """
        if self.assignment_complete(assignment):
            return assignment
        var = self.select_unassigned_variable(assignment)
        for value in self.order_domain_values(var, assignment):
            assignment[var] = value
            if self.consistent(assignment):
                assignment = copy.deepcopy(assignment)
                result = self.backtrack(assignment)
                if result is not None:
                    return result
            del assignment[var]
        return None

    def all_arcs(self):
        """Returns a list of all of the arcs in the given domain"""
        arcs = list()
        for var in self.crossword.variables:
            neighbors = self.crossword.neighbors(var)
            for neighbor in neighbors:
                arcs.append((var, neighbor))

        return arcs


def main():

    # Check usage
    if len(sys.argv) not in [3, 4]:
        sys.exit("Usage: python generate.py structure words [output]")

    # Parse command-line arguments
    structure = sys.argv[1]
    words = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) == 4 else None

    # Generate crossword
    crossword = Crossword(structure, words)
    creator = CrosswordCreator(crossword)
    assignment = creator.solve()

    # Print result
    if assignment is None:
        print("No solution.")
    else:
        creator.print(assignment)
        if output:
            creator.save(assignment, output)


if __name__ == "__main__":
    main()
