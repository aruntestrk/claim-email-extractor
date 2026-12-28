"""Hides personal details (PII) in an email before the AI sees it.

PII means personally identifiable information: anything that points to a real person.
The AI does not need it to find the claim details, so it never leaves our system.

Masked:      email addresses -> [EMAIL]
Not masked:  phone numbers and names, left out on purpose to keep this demo small
"""

import re

# The shape of an address, such as jane.doe+claims@mail.example.com
#   (?<!...)          start at the beginning of a word, not in the middle of one
#   [\w.%+'-]+        the part before the @: letters, digits and a few symbols
#   @                 always there, so ordinary words, dates and amounts never match
#   [\w-]+            the first part of the domain: "mail"
#   (?:\.[\w-]+)+     one or more parts that start with a dot: ".example" ".com"
#                     A full stop that ends the sentence is not taken.
EMAIL_ADDRESS = re.compile(r"(?<![\w.%+'-])[\w.%+'-]+@[\w-]+(?:\.[\w-]+)+")


def mask_pii(text: str) -> str:
    """Return the text with every email address replaced by [EMAIL]."""
    return EMAIL_ADDRESS.sub("[EMAIL]", text)
