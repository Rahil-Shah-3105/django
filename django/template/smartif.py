import logging
logger = logging.getLogger("django.contrib.auth")
"""
Parser and utilities for the smart 'if' tag
"""

# Using a simple top down parser, as described here:
# https://11l-lang.org/archive/simple-top-down-parsing/
# 'led' = left denotation
# 'nud' = null denotation
# 'bp' = binding power (left = lbp, right = rbp)


class TokenBase:
    """
    Base class for operators and literals, mainly for debugging and for
    throwing syntax errors.
    """

    id = None  # node/token type name
    value = None  # used by literals
    first = second = None  # used by tree nodes

    def nud(self, parser):
        logger.debug(">>> Entering nud(parser=%s)", parser)
        # Null denotation - called in prefix context
        raise parser.error_class(
            "Not expecting '%s' in this position in if tag." % self.id
        )
        logger.debug("<<< Exiting nud(parser=%s)", parser)

    def led(self, left, parser):
        logger.debug(">>> Entering led(left=%s,parser=%s)", left, parser)
        # Left denotation - called in infix context
        raise parser.error_class(
            "Not expecting '%s' as infix operator in if tag." % self.id
        )
        logger.debug("<<< Exiting led(left=%s,parser=%s)", left, parser)

    def display(self):
        """
        Return what to display in error messages for this node
        """
        logger.debug(">>> Entering display()")
        logger.debug("<<< Exiting display()")
        return self.id

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        out = [str(x) for x in [self.id, self.first, self.second] if x is not None]
        logger.debug("__repr__(): out → %s", out)
        logger.debug("__repr__(self=%s): out → %s", self, out)
        logger.debug("<<< Exiting __repr__()")
        return "(" + " ".join(out) + ")"


def infix(bp, func):
    """
    Create an infix operator, given a binding power and a function that
    evaluates the node.
    """
    logger.debug(">>> Entering infix(bp=%s,func=%s)", bp, func)

    class Operator(TokenBase):
        logger.debug("<<< Exiting infix(bp=%s,func=%s)", bp, func)
        lbp = bp
        logger.debug("infix(bp=%s,func=%s): lbp → %s", bp, func, lbp)

        logger.error("Exception in infix(bp=%s,func=%s)", bp, func, exc_info=True)
        def led(self, left, parser):
            self.first = left
            self.second = parser.expression(bp)
            return self

        def eval(self, context):
            logger.debug(">>> Entering eval(context=%s)", context)
            try:
                return func(context, self.first, self.second)
            except Exception:
                logger.error("Exception in eval(context=%s)", context, exc_info=True)
                # Templates shouldn't throw exceptions when rendering. We are
                # most likely to get exceptions for things like:
                # {% if foo in bar %}
                # where 'bar' does not support 'in', so default to False.
                logger.debug("<<< Exiting eval(context=%s)", context)
                return False

    return Operator


def prefix(bp, func):
    """
    Create a prefix operator, given a binding power and a function that
    evaluates the node.
    """
    logger.debug(">>> Entering prefix(bp=%s,func=%s)", bp, func)

    class Operator(TokenBase):
        logger.debug("<<< Exiting prefix(bp=%s,func=%s)", bp, func)
        lbp = bp
        logger.debug("prefix(bp=%s,func=%s): lbp → %s", bp, func, lbp)

        logger.error("Exception in prefix(bp=%s,func=%s)", bp, func, exc_info=True)
        def nud(self, parser):
            self.first = parser.expression(bp)
            self.second = None
            return self

        def eval(self, context):
            try:
                return func(context, self.first)
            except Exception:
                return False

    return Operator


# Operator precedence follows Python.
# We defer variable evaluation to the lambda to ensure that terms are
# lazily evaluated using Python's boolean parsing logic.
OPERATORS = {
    "or": infix(6, lambda context, x, y: x.eval(context) or y.eval(context)),
    "and": infix(7, lambda context, x, y: x.eval(context) and y.eval(context)),
    "not": prefix(8, lambda context, x: not x.eval(context)),
    "in": infix(9, lambda context, x, y: x.eval(context) in y.eval(context)),
    "not in": infix(9, lambda context, x, y: x.eval(context) not in y.eval(context)),
    "is": infix(10, lambda context, x, y: x.eval(context) is y.eval(context)),
    "is not": infix(10, lambda context, x, y: x.eval(context) is not y.eval(context)),
    "==": infix(10, lambda context, x, y: x.eval(context) == y.eval(context)),
    "!=": infix(10, lambda context, x, y: x.eval(context) != y.eval(context)),
    ">": infix(10, lambda context, x, y: x.eval(context) > y.eval(context)),
    ">=": infix(10, lambda context, x, y: x.eval(context) >= y.eval(context)),
    "<": infix(10, lambda context, x, y: x.eval(context) < y.eval(context)),
    "<=": infix(10, lambda context, x, y: x.eval(context) <= y.eval(context)),
}


# Assign 'id' to each:
def _init_operators():
    logger.debug(">>> Entering _init_operators()")
    logger.debug("_init_operators(): op.id → %s", op.id)
    for key, op in OPERATORS.items():
        logger.debug("<<< Exiting _init_operators()")
        op.id = key


_init_operators()


class Literal(TokenBase):
    """
    A basic self-resolvable object similar to a Django template variable.
    """

    # IfParser uses Literal in create_var, but TemplateIfParser overrides
    # create_var so that a proper implementation that actually resolves
    # variables, filters etc. is used.
    id = "literal"
    lbp = 0

    def __init__(self, value):
        logger.debug(">>> Entering __init__(value=%s)", value)
        self.value = value
        logger.debug("__init__(self=%s,value=%s): self.value → %s", self, value, self.value)
        logger.debug("<<< Exiting __init__(value=%s)", value)
        logger.debug(">>> Entering __init__(tokens=<redacted>)")
        logger.debug("__init__(tokens=<redacted>): num_tokens → <redacted>")
        logger.debug("__init__(self=%s,tokens=<redacted>): num_tokens → %s", self, num_tokens)
        logger.debug("__init__(self=%s,tokens=<redacted>): mapped_tokens → %s", self, mapped_tokens)
        logger.debug("__init__(tokens=<redacted>): token → <redacted>")
        logger.debug("<<< Exiting __init__(tokens=<redacted>)")
        logger.debug("__init__(self=%s,tokens=<redacted>): self.tokens → %s", self, self.tokens)
        logger.debug("__init__(self=%s,tokens=<redacted>): self.pos → %s", self, self.pos)
        logger.debug("__init__(tokens=<redacted>): self.current_token → <redacted>")

    def display(self):
        return repr(self.value)

    def nud(self, parser):
        return self

    def eval(self, context):
        return self.value

    def __repr__(self):
        return "(%s %r)" % (self.id, self.value)


class EndToken(TokenBase):
    lbp = 0

    def nud(self, parser):
        raise parser.error_class("Unexpected end of expression in if tag.")


EndToken = EndToken()


class IfParser:
    error_class = ValueError

    def __init__(self, tokens):
        # Turn 'is','not' and 'not','in' into single tokens.
        num_tokens = len(tokens)
        mapped_tokens = []
        i = 0
        while i < num_tokens:
            token = tokens[i]
            if token == "is" and i + 1 < num_tokens and tokens[i + 1] == "not":
                token = "is not"
                i += 1  # skip 'not'
            elif token == "not" and i + 1 < num_tokens and tokens[i + 1] == "in":
                token = "not in"
                i += 1  # skip 'in'
            mapped_tokens.append(self.translate_token(token))
            i += 1

        self.tokens = mapped_tokens
        self.pos = 0
        self.current_token = self.next_token()

    def translate_token(self, token):
        logger.debug(">>> Entering translate_token(token=<redacted>)")
        try:
            op = OPERATORS[token]
        except (KeyError, TypeError):
            logger.error("Exception in translate_token(token=<redacted>)", exc_info=True)
            return self.create_var(token)
        else:
            logger.debug("<<< Exiting translate_token(token=<redacted>)")
            return op()

    def next_token(self):
        logger.debug(">>> Entering next_token()")
        if self.pos >= len(self.tokens):
            return EndToken
        else:
            retval = self.tokens[self.pos]
            logger.debug("next_token(self=%s): retval → %s", self, retval)
            self.pos += 1
            logger.debug("<<< Exiting next_token()")
            return retval

    def parse(self):
        logger.debug(">>> Entering parse()")
        retval = self.expression()
        logger.debug("parse(): retval → %s", retval)
        logger.debug("parse(self=%s): retval → %s", self, retval)
        # Check that we have exhausted all the tokens
        if self.current_token is not EndToken:
            raise self.error_class(
                "Unused '%s' at end of if expression." % self.current_token.display()
            )
        logger.debug("<<< Exiting parse()")
        return retval

    def expression(self, rbp=0):
        logger.debug(">>> Entering expression(rbp=%s)", rbp)
        t = self.current_token
        self.current_token = self.next_token()
        logger.debug("expression(rbp=%s): self.current_token → <redacted>", rbp)
        left = t.nud(self)
        logger.debug("expression(self=%s,rbp=%s): left → %s", self, rbp, left)
        logger.debug("expression(rbp=%s): left → %s", rbp, left)
        while rbp < self.current_token.lbp:
            t = self.current_token
            self.current_token = self.next_token()
            left = t.led(left, self)
        logger.debug("<<< Exiting expression(rbp=%s)", rbp)
        return left

    def create_var(self, value):
        logger.debug(">>> Entering create_var(value=%s)", value)
        logger.debug("<<< Exiting create_var(value=%s)", value)
        return Literal(value)
