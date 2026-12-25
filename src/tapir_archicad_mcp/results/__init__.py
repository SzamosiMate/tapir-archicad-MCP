"""Retained command results: contracts, references, normalization, delivery and reading.

Results stay at the positions of their inputs. For the inputs A, B and C, where B failed in an earlier command:

    sent to Archicad:  A, C
    answered:          result of A, result of C
    stored:            result of A, gap, result of C

A command can return several lists that follow the same input, such as an execution result and a created ID.
"""
