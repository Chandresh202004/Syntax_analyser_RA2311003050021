import sys
import re


# ==================== TOKEN TYPES ====================
TOKEN_TYPES = {
    "KEYWORD": [
        "auto", "break", "case", "char", "const", "continue", "default", "do",
        "double", "else", "enum", "extern", "float", "for", "goto", "if",
        "int", "long", "register", "return", "short", "signed", "sizeof", "static",
        "struct", "switch", "typedef", "union", "unsigned", "void", "volatile", "while",
        "print", "input", "def", "class", "import", "from", "as", "try", "except",
        "finally", "raise", "with", "yield", "lambda", "pass", "True", "False", "None",
        "and", "or", "not", "in", "is", "elif"
    ]
}


# ==================== TOKEN CLASS ====================
class Token:
    def __init__(self, token_type, value, line, column):
        self.type = token_type
        self.value = value
        self.line = line
        self.column = column

    def __str__(self):
        return f"| {self.type:<16} | {self.value:<30} | Ln {self.line:<4} Col {self.column:<4} |"


# ==================== LEXER CLASS ====================
class Lexer:
    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens = []

    def current_char(self):
        if self.pos < len(self.source):
            return self.source[self.pos]
        return None

    def peek_char(self):
        if self.pos + 1 < len(self.source):
            return self.source[self.pos + 1]
        return None

    def advance(self):
        if self.current_char() == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        self.pos += 1

    def skip_whitespace(self):
        while self.current_char() is not None and self.current_char() in ' \t\r':
            self.advance()

    def add_token(self, token_type, value, line, column):
        self.tokens.append(Token(token_type, value, line, column))

    def lex_number(self):
        start_line = self.line
        start_col = self.column
        num_str = ""
        is_float = False
        while self.current_char() is not None and (self.current_char().isdigit() or self.current_char() == '.'):
            if self.current_char() == '.':
                if is_float:
                    break
                is_float = True
            num_str += self.current_char()
            self.advance()
        token_type = "FLOAT" if is_float else "INTEGER"
        self.add_token(token_type, num_str, start_line, start_col)

    def lex_identifier(self):
        start_line = self.line
        start_col = self.column
        word = ""
        while self.current_char() is not None and (self.current_char().isalnum() or self.current_char() == '_'):
            word += self.current_char()
            self.advance()
        if word in TOKEN_TYPES["KEYWORD"]:
            self.add_token("KEYWORD", word, start_line, start_col)
        else:
            self.add_token("IDENTIFIER", word, start_line, start_col)

    def lex_string(self, quote_char):
        start_line = self.line
        start_col = self.column
        string_val = quote_char
        self.advance()
        while self.current_char() is not None and self.current_char() != quote_char:
            if self.current_char() == '\\':
                string_val += self.current_char()
                self.advance()
            if self.current_char() is not None:
                string_val += self.current_char()
                self.advance()
        if self.current_char() == quote_char:
            string_val += self.current_char()
            self.advance()
        self.add_token("STRING", string_val, start_line, start_col)

    def lex_single_comment(self):
        start_line = self.line
        start_col = self.column
        comment = ""
        while self.current_char() is not None and self.current_char() != '\n':
            comment += self.current_char()
            self.advance()
        self.add_token("COMMENT", comment, start_line, start_col)

    def lex_multi_comment(self):
        start_line = self.line
        start_col = self.column
        comment = "/*"
        self.advance()
        self.advance()
        while self.current_char() is not None:
            if self.current_char() == '*' and self.peek_char() == '/':
                comment += "*/"
                self.advance()
                self.advance()
                break
            comment += self.current_char()
            self.advance()
        self.add_token("COMMENT", comment, start_line, start_col)

    def lex_preprocessor(self):
        start_line = self.line
        start_col = self.column
        directive = ""
        while self.current_char() is not None and self.current_char() != '\n':
            directive += self.current_char()
            self.advance()
        self.add_token("PREPROCESSOR", directive, start_line, start_col)

    def lex_newline(self):
        start_line = self.line
        start_col = self.column
        self.add_token("NEWLINE", "\\n", start_line, start_col)
        self.advance()

    def tokenize(self):
        multi_char_ops = [
            "==", "!=", "<=", ">=", "&&", "||", "++", "--",
            "+=", "-=", "*=", "/=", "<<", ">>", "->", "**", "//",
        ]
        single_ops = set("+-*/%=<>!&|^~?:@")
        delimiters = set("(){}[];,.")

        while self.pos < len(self.source):
            self.skip_whitespace()
            ch = self.current_char()
            if ch is None:
                break
            if ch == '\n':
                self.lex_newline()
                continue
            if ch == '#':
                self.lex_preprocessor()
                continue
            if ch == '/' and self.peek_char() == '/':
                self.lex_single_comment()
                continue
            if ch == '/' and self.peek_char() == '*':
                self.lex_multi_comment()
                continue
            if ch.isdigit():
                self.lex_number()
                continue
            if ch.isalpha() or ch == '_':
                self.lex_identifier()
                continue
            if ch in ('"', "'"):
                self.lex_string(ch)
                continue
            if self.peek_char() is not None:
                two_char = ch + self.peek_char()
                if two_char in multi_char_ops:
                    self.add_token("OPERATOR", two_char, self.line, self.column)
                    self.advance()
                    self.advance()
                    continue
            if ch in single_ops:
                self.add_token("OPERATOR", ch, self.line, self.column)
                self.advance()
                continue
            if ch in delimiters:
                self.add_token("DELIMITER", ch, self.line, self.column)
                self.advance()
                continue
            self.add_token("UNKNOWN", ch, self.line, self.column)
            self.advance()

        return self.tokens


# ==================== AST NODE CLASS ====================
class ASTNode:
    def __init__(self, node_type, value=None, line=0, column=0):
        self.type = node_type
        self.value = value
        self.line = line
        self.column = column
        self.children = []

    def add_child(self, child):
        if child is not None:
            self.children.append(child)
        return self

    def count_nodes(self):
        count = 1
        for child in self.children:
            count += child.count_nodes()
        return count


# ==================== PARSE ERROR CLASS ====================
class ParseError:
    def __init__(self, message, line, column, token_value=None):
        self.message = message
        self.line = line
        self.column = column
        self.token_value = token_value

    def __str__(self):
        loc = f"Ln {self.line} Col {self.column}"
        token_info = f" near '{self.token_value}'" if self.token_value else ""
        return f"  [SYNTAX ERROR] {self.message} at {loc}{token_info}"


# ==================== PARSER CLASS ====================
class Parser:
    def __init__(self, tokens):
        self.tokens = [t for t in tokens if t.type not in ("NEWLINE", "COMMENT")]
        self.pos = 0
        self.errors = []
        self.ast = ASTNode("PROGRAM")

    def current_token(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def peek_token(self, offset=1):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return None

    def advance(self):
        token = self.current_token()
        self.pos += 1
        return token

    def add_error(self, message, token=None):
        if token is None:
            token = self.current_token()
        if token:
            self.errors.append(ParseError(message, token.line, token.column, token.value))
        else:
            self.errors.append(ParseError(message, 0, 0, "EOF"))

    def expect(self, token_type, value=None):
        token = self.current_token()
        if token is None:
            self.add_error(f"Expected {token_type}" + (f" '{value}'" if value else "") + ", got EOF")
            return None
        if token.type != token_type or (value is not None and token.value != value):
            expected = f"{token_type}" + (f" '{value}'" if value else "")
            self.add_error(f"Expected {expected}, got '{token.value}'", token)
            return None
        return self.advance()

    def match(self, token_type, value=None):
        token = self.current_token()
        if token is None:
            return False
        if token.type != token_type:
            return False
        if value is not None and token.value != value:
            return False
        return True

    def match_any_keyword(self, keywords):
        token = self.current_token()
        if token and token.type == "KEYWORD" and token.value in keywords:
            return True
        return False

    # ==================== GRAMMAR RULES ====================

    def parse(self):
        while self.current_token() is not None:
            if self.match("PREPROCESSOR"):
                node = ASTNode("PREPROCESSOR", self.current_token().value,
                               self.current_token().line, self.current_token().column)
                self.ast.add_child(node)
                self.advance()
                continue
            stmt = self.parse_statement()
            if stmt:
                self.ast.add_child(stmt)
            else:
                if self.current_token() is not None:
                    self.add_error(f"Unexpected token '{self.current_token().value}'")
                    self.advance()
        return self.ast

    def parse_statement(self):
        token = self.current_token()
        if token is None:
            return None
        c_types = ["int", "float", "double", "char", "void", "long", "short",
                    "signed", "unsigned", "auto", "static", "extern", "register",
                    "const", "volatile"]
        if token.type == "KEYWORD" and token.value in c_types:
            return self.parse_declaration_or_function()
        if self.match("KEYWORD", "struct"):
            return self.parse_struct()
        if self.match("KEYWORD", "enum"):
            return self.parse_enum()
        if self.match("KEYWORD", "typedef"):
            return self.parse_typedef()
        if self.match("KEYWORD", "return"):
            return self.parse_return()
        if self.match("KEYWORD", "if"):
            return self.parse_if()
        if self.match("KEYWORD", "while"):
            return self.parse_while()
        if self.match("KEYWORD", "do"):
            return self.parse_do_while()
        if self.match("KEYWORD", "for"):
            return self.parse_for()
        if self.match("KEYWORD", "switch"):
            return self.parse_switch()
        if self.match("KEYWORD", "break"):
            return self.parse_break()
        if self.match("KEYWORD", "continue"):
            return self.parse_continue()
        if self.match("KEYWORD", "goto"):
            return self.parse_goto()
        if self.match("KEYWORD", "def"):
            return self.parse_python_def()
        if self.match("KEYWORD", "class"):
            return self.parse_python_class()
        if self.match("KEYWORD", "import") or self.match("KEYWORD", "from"):
            return self.parse_python_import()
        if self.match("KEYWORD", "elif"):
            return self.parse_elif()
        if self.match("KEYWORD", "try"):
            return self.parse_python_try()
        if self.match("KEYWORD", "except"):
            return self.parse_python_except()
        if self.match("KEYWORD", "finally"):
            return self.parse_python_finally()
        if self.match("KEYWORD", "with"):
            return self.parse_python_with()
        if self.match("KEYWORD", "raise"):
            return self.parse_python_raise()
        if self.match("KEYWORD", "pass"):
            return self.parse_python_pass()
        if self.match("KEYWORD", "yield"):
            return self.parse_python_yield()
        if self.match("KEYWORD", "print"):
            return self.parse_expression_statement()
        if self.match("DELIMITER", "{"):
            return self.parse_block()
        if token.type in ("IDENTIFIER", "INTEGER", "FLOAT", "STRING",
                          "DELIMITER", "OPERATOR", "KEYWORD"):
            return self.parse_expression_statement()
        return None

    def parse_declaration_or_function(self):
        start_token = self.current_token()
        node_line = start_token.line
        node_col = start_token.column
        type_str = ""
        c_types = ["int", "float", "double", "char", "void", "long", "short",
                    "signed", "unsigned", "auto", "static", "extern", "register",
                    "const", "volatile"]
        while self.current_token() and self.current_token().type == "KEYWORD" \
                and self.current_token().value in c_types:
            type_str += (" " if type_str else "") + self.current_token().value
            self.advance()
        while self.match("OPERATOR", "*"):
            type_str += "*"
            self.advance()
        if not self.match("IDENTIFIER"):
            self.add_error(f"Expected identifier after type '{type_str}'")
            return ASTNode("ERROR", type_str, node_line, node_col)
        name_token = self.advance()
        if self.match("DELIMITER", "("):
            return self.parse_function_definition(type_str, name_token, node_line, node_col)
        node = ASTNode("VAR_DECL", type_str, node_line, node_col)
        var_node = ASTNode("VARIABLE", name_token.value, name_token.line, name_token.column)
        if self.match("DELIMITER", "["):
            self.advance()
            if self.current_token() and self.current_token().type in ("INTEGER", "IDENTIFIER"):
                var_node.add_child(ASTNode("ARRAY_SIZE", self.current_token().value,
                                           self.current_token().line, self.current_token().column))
                self.advance()
            self.expect("DELIMITER", "]")
        if self.match("OPERATOR", "="):
            self.advance()
            expr = self.parse_expression()
            if expr:
                init_node = ASTNode("INITIALIZER")
                init_node.add_child(expr)
                var_node.add_child(init_node)
        node.add_child(var_node)
        while self.match("DELIMITER", ","):
            self.advance()
            if self.match("OPERATOR", "*"):
                self.advance()
            if self.match("IDENTIFIER"):
                nv = self.advance()
                nn = ASTNode("VARIABLE", nv.value, nv.line, nv.column)
                if self.match("OPERATOR", "="):
                    self.advance()
                    expr = self.parse_expression()
                    if expr:
                        init = ASTNode("INITIALIZER")
                        init.add_child(expr)
                        nn.add_child(init)
                node.add_child(nn)
        self.expect("DELIMITER", ";")
        return node

    def parse_function_definition(self, return_type, name_token, line, col):
        node = ASTNode("FUNC_DEF", name_token.value, line, col)
        node.add_child(ASTNode("RETURN_TYPE", return_type, line, col))
        params_node = ASTNode("PARAMETERS")
        self.expect("DELIMITER", "(")
        if not self.match("DELIMITER", ")"):
            self.parse_parameter_list(params_node)
        self.expect("DELIMITER", ")")
        node.add_child(params_node)
        if self.match("DELIMITER", "{"):
            node.add_child(self.parse_block())
        else:
            self.expect("DELIMITER", ";")
        return node

    def parse_parameter_list(self, params_node):
        while True:
            param = ASTNode("PARAM")
            type_str = ""
            c_types = ["int", "float", "double", "char", "void", "long", "short",
                        "signed", "unsigned", "const"]
            while self.current_token() and self.current_token().type == "KEYWORD" \
                    and self.current_token().value in c_types:
                type_str += (" " if type_str else "") + self.current_token().value
                self.advance()
            while self.match("OPERATOR", "*"):
                type_str += "*"
                self.advance()
            if type_str:
                param.add_child(ASTNode("TYPE", type_str))
            if self.match("IDENTIFIER"):
                name = self.advance()
                param.add_child(ASTNode("NAME", name.value, name.line, name.column))
            params_node.add_child(param)
            if self.match("DELIMITER", ","):
                self.advance()
            else:
                break

    def parse_block(self):
        token = self.current_token()
        node = ASTNode("BLOCK", None, token.line if token else 0, token.column if token else 0)
        self.expect("DELIMITER", "{")
        while self.current_token() is not None and not self.match("DELIMITER", "}"):
            stmt = self.parse_statement()
            if stmt:
                node.add_child(stmt)
            else:
                if self.current_token() and not self.match("DELIMITER", "}"):
                    self.add_error(f"Unexpected token in block")
                    self.advance()
        self.expect("DELIMITER", "}")
        return node

    def parse_return(self):
        token = self.advance()
        node = ASTNode("RETURN", None, token.line, token.column)
        if not self.match("DELIMITER", ";"):
            expr = self.parse_expression()
            if expr:
                node.add_child(expr)
        self.expect("DELIMITER", ";")
        return node

    def parse_if(self):
        token = self.advance()
        node = ASTNode("IF", None, token.line, token.column)
        if self.match("DELIMITER", "("):
            self.advance()
            cond = self.parse_expression()
            cn = ASTNode("CONDITION")
            if cond:
                cn.add_child(cond)
            node.add_child(cn)
            self.expect("DELIMITER", ")")
        else:
            cond = self.parse_expression()
            cn = ASTNode("CONDITION")
            if cond:
                cn.add_child(cond)
            node.add_child(cn)
            if self.match("OPERATOR", ":"):
                self.advance()
        if self.match("DELIMITER", "{"):
            node.add_child(self.parse_block())
        else:
            stmt = self.parse_statement()
            if stmt:
                body = ASTNode("BODY")
                body.add_child(stmt)
                node.add_child(body)
        if self.match("KEYWORD", "else"):
            self.advance()
            if self.match("KEYWORD", "if"):
                en = ASTNode("ELSE_IF")
                en.add_child(self.parse_if())
                node.add_child(en)
            elif self.match("DELIMITER", "{"):
                en = ASTNode("ELSE")
                en.add_child(self.parse_block())
                node.add_child(en)
            else:
                if self.match("OPERATOR", ":"):
                    self.advance()
                en = ASTNode("ELSE")
                stmt = self.parse_statement()
                if stmt:
                    en.add_child(stmt)
                node.add_child(en)
        return node

    def parse_elif(self):
        token = self.advance()
        node = ASTNode("ELIF", None, token.line, token.column)
        cond = self.parse_expression()
        cn = ASTNode("CONDITION")
        if cond:
            cn.add_child(cond)
        node.add_child(cn)
        if self.match("OPERATOR", ":"):
            self.advance()
        stmt = self.parse_statement()
        if stmt:
            body = ASTNode("BODY")
            body.add_child(stmt)
            node.add_child(body)
        return node

    def parse_while(self):
        token = self.advance()
        node = ASTNode("WHILE", None, token.line, token.column)
        if self.match("DELIMITER", "("):
            self.advance()
            cond = self.parse_expression()
            cn = ASTNode("CONDITION")
            if cond:
                cn.add_child(cond)
            node.add_child(cn)
            self.expect("DELIMITER", ")")
        else:
            cond = self.parse_expression()
            cn = ASTNode("CONDITION")
            if cond:
                cn.add_child(cond)
            node.add_child(cn)
            if self.match("OPERATOR", ":"):
                self.advance()
        if self.match("DELIMITER", "{"):
            node.add_child(self.parse_block())
        else:
            stmt = self.parse_statement()
            if stmt:
                body = ASTNode("BODY")
                body.add_child(stmt)
                node.add_child(body)
        return node

    def parse_do_while(self):
        token = self.advance()
        node = ASTNode("DO_WHILE", None, token.line, token.column)
        if self.match("DELIMITER", "{"):
            node.add_child(self.parse_block())
        self.expect("KEYWORD", "while")
        if self.match("DELIMITER", "("):
            self.advance()
            cond = self.parse_expression()
            cn = ASTNode("CONDITION")
            if cond:
                cn.add_child(cond)
            node.add_child(cn)
            self.expect("DELIMITER", ")")
        self.expect("DELIMITER", ";")
        return node

    def parse_for(self):
        token = self.advance()
        node = ASTNode("FOR", None, token.line, token.column)
        if self.match("DELIMITER", "("):
            self.advance()
            init_n = ASTNode("INIT")
            if not self.match("DELIMITER", ";"):
                expr = self.parse_expr_or_decl()
                if expr:
                    init_n.add_child(expr)
            node.add_child(init_n)
            if self.match("DELIMITER", ";"):
                self.advance()
            cond_n = ASTNode("CONDITION")
            if not self.match("DELIMITER", ";"):
                cond = self.parse_expression()
                if cond:
                    cond_n.add_child(cond)
            node.add_child(cond_n)
            if self.match("DELIMITER", ";"):
                self.advance()
            upd_n = ASTNode("UPDATE")
            if not self.match("DELIMITER", ")"):
                upd = self.parse_expression()
                if upd:
                    upd_n.add_child(upd)
            node.add_child(upd_n)
            self.expect("DELIMITER", ")")
            if self.match("DELIMITER", "{"):
                node.add_child(self.parse_block())
            else:
                stmt = self.parse_statement()
                if stmt:
                    body = ASTNode("BODY")
                    body.add_child(stmt)
                    node.add_child(body)
        else:
            if self.match("IDENTIFIER"):
                vt = self.advance()
                node.add_child(ASTNode("ITERATOR", vt.value, vt.line, vt.column))
            self.expect("KEYWORD", "in")
            iterable = self.parse_expression()
            if iterable:
                itn = ASTNode("ITERABLE")
                itn.add_child(iterable)
                node.add_child(itn)
            if self.match("OPERATOR", ":"):
                self.advance()
            stmt = self.parse_statement()
            if stmt:
                body = ASTNode("BODY")
                body.add_child(stmt)
                node.add_child(body)
        return node

    def parse_switch(self):
        token = self.advance()
        node = ASTNode("SWITCH", None, token.line, token.column)
        self.expect("DELIMITER", "(")
        expr = self.parse_expression()
        en = ASTNode("SWITCH_EXPR")
        if expr:
            en.add_child(expr)
        node.add_child(en)
        self.expect("DELIMITER", ")")
        self.expect("DELIMITER", "{")
        while self.current_token() and not self.match("DELIMITER", "}"):
            if self.match("KEYWORD", "case"):
                ct = self.advance()
                cn = ASTNode("CASE", None, ct.line, ct.column)
                ce = self.parse_expression()
                if ce:
                    cn.add_child(ce)
                self.expect("OPERATOR", ":")
                while self.current_token() and \
                        not self.match("KEYWORD", "case") and \
                        not self.match("KEYWORD", "default") and \
                        not self.match("DELIMITER", "}"):
                    stmt = self.parse_statement()
                    if stmt:
                        cn.add_child(stmt)
                    else:
                        break
                node.add_child(cn)
            elif self.match("KEYWORD", "default"):
                dt = self.advance()
                dn = ASTNode("DEFAULT", None, dt.line, dt.column)
                self.expect("OPERATOR", ":")
                while self.current_token() and not self.match("DELIMITER", "}"):
                    stmt = self.parse_statement()
                    if stmt:
                        dn.add_child(stmt)
                    else:
                        break
                node.add_child(dn)
            else:
                self.add_error("Expected 'case' or 'default'")
                self.advance()
        self.expect("DELIMITER", "}")
        return node

    def parse_break(self):
        t = self.advance()
        n = ASTNode("BREAK", None, t.line, t.column)
        if self.match("DELIMITER", ";"):
            self.advance()
        return n

    def parse_continue(self):
        t = self.advance()
        n = ASTNode("CONTINUE", None, t.line, t.column)
        if self.match("DELIMITER", ";"):
            self.advance()
        return n

    def parse_goto(self):
        t = self.advance()
        n = ASTNode("GOTO", None, t.line, t.column)
        if self.match("IDENTIFIER"):
            label = self.advance()
            n.add_child(ASTNode("LABEL", label.value, label.line, label.column))
        self.expect("DELIMITER", ";")
        return n

    def parse_struct(self):
        t = self.advance()
        n = ASTNode("STRUCT", None, t.line, t.column)
        if self.match("IDENTIFIER"):
            name = self.advance()
            n.value = name.value
        if self.match("DELIMITER", "{"):
            n.add_child(self.parse_block())
        if self.match("DELIMITER", ";"):
            self.advance()
        return n

    def parse_enum(self):
        t = self.advance()
        n = ASTNode("ENUM", None, t.line, t.column)
        if self.match("IDENTIFIER"):
            name = self.advance()
            n.value = name.value
        if self.match("DELIMITER", "{"):
            self.advance()
            while self.current_token() and not self.match("DELIMITER", "}"):
                if self.match("IDENTIFIER"):
                    ev = self.advance()
                    m = ASTNode("MEMBER", ev.value, ev.line, ev.column)
                    if self.match("OPERATOR", "="):
                        self.advance()
                        expr = self.parse_expression()
                        if expr:
                            m.add_child(expr)
                    n.add_child(m)
                if self.match("DELIMITER", ","):
                    self.advance()
                else:
                    break
            self.expect("DELIMITER", "}")
        if self.match("DELIMITER", ";"):
            self.advance()
        return n

    def parse_typedef(self):
        t = self.advance()
        n = ASTNode("TYPEDEF", None, t.line, t.column)
        parts = []
        while self.current_token() and not self.match("DELIMITER", ";"):
            parts.append(self.current_token().value)
            self.advance()
        if parts:
            n.value = " ".join(parts)
        self.expect("DELIMITER", ";")
        return n

    def parse_python_def(self):
        t = self.advance()
        n = ASTNode("FUNC_DEF", None, t.line, t.column)
        if self.match("IDENTIFIER"):
            name = self.advance()
            n.value = name.value
        pn = ASTNode("PARAMETERS")
        if self.match("DELIMITER", "("):
            self.advance()
            while not self.match("DELIMITER", ")") and self.current_token():
                if self.match("OPERATOR", "*"):
                    self.advance()
                if self.match("IDENTIFIER"):
                    pt = self.advance()
                    p = ASTNode("PARAM", pt.value, pt.line, pt.column)
                    if self.match("OPERATOR", "="):
                        self.advance()
                        d = self.parse_expression()
                        if d:
                            dn = ASTNode("DEFAULT")
                            dn.add_child(d)
                            p.add_child(dn)
                    pn.add_child(p)
                if self.match("DELIMITER", ","):
                    self.advance()
                else:
                    break
            self.expect("DELIMITER", ")")
        n.add_child(pn)
        if self.match("OPERATOR", ":"):
            self.advance()
        return n

    def parse_python_class(self):
        t = self.advance()
        n = ASTNode("CLASS_DEF", None, t.line, t.column)
        if self.match("IDENTIFIER"):
            name = self.advance()
            n.value = name.value
        if self.match("DELIMITER", "("):
            self.advance()
            bases = ASTNode("BASES")
            while not self.match("DELIMITER", ")") and self.current_token():
                if self.match("IDENTIFIER"):
                    b = self.advance()
                    bases.add_child(ASTNode("BASE", b.value, b.line, b.column))
                if self.match("DELIMITER", ","):
                    self.advance()
                else:
                    break
            self.expect("DELIMITER", ")")
            n.add_child(bases)
        if self.match("OPERATOR", ":"):
            self.advance()
        return n

    def parse_python_import(self):
        t = self.advance()
        n = ASTNode("IMPORT", None, t.line, t.column)
        if t.value == "from":
            if self.match("IDENTIFIER"):
                mod = self.advance()
                n.add_child(ASTNode("MODULE", mod.value, mod.line, mod.column))
            self.expect("KEYWORD", "import")
            while self.match("IDENTIFIER"):
                imp = self.advance()
                in_ = ASTNode("NAME", imp.value, imp.line, imp.column)
                if self.match("KEYWORD", "as"):
                    self.advance()
                    if self.match("IDENTIFIER"):
                        alias = self.advance()
                        in_.add_child(ASTNode("ALIAS", alias.value))
                n.add_child(in_)
                if self.match("DELIMITER", ","):
                    self.advance()
                else:
                    break
        else:
            while self.match("IDENTIFIER"):
                mod = self.advance()
                mn = ASTNode("MODULE", mod.value, mod.line, mod.column)
                while self.match("DELIMITER", "."):
                    self.advance()
                    if self.match("IDENTIFIER"):
                        sub = self.advance()
                        mn.value += "." + sub.value
                if self.match("KEYWORD", "as"):
                    self.advance()
                    if self.match("IDENTIFIER"):
                        alias = self.advance()
                        mn.add_child(ASTNode("ALIAS", alias.value))
                n.add_child(mn)
                if self.match("DELIMITER", ","):
                    self.advance()
                else:
                    break
        return n

    def parse_python_try(self):
        t = self.advance()
        n = ASTNode("TRY", None, t.line, t.column)
        if self.match("OPERATOR", ":"):
            self.advance()
        return n

    def parse_python_except(self):
        t = self.advance()
        n = ASTNode("EXCEPT", None, t.line, t.column)
        if self.current_token() and not self.match("OPERATOR", ":"):
            expr = self.parse_expression()
            if expr:
                n.add_child(expr)
            if self.match("KEYWORD", "as"):
                self.advance()
                if self.match("IDENTIFIER"):
                    alias = self.advance()
                    n.add_child(ASTNode("ALIAS", alias.value, alias.line, alias.column))
        if self.match("OPERATOR", ":"):
            self.advance()
        return n

    def parse_python_finally(self):
        t = self.advance()
        n = ASTNode("FINALLY", None, t.line, t.column)
        if self.match("OPERATOR", ":"):
            self.advance()
        return n

    def parse_python_with(self):
        t = self.advance()
        n = ASTNode("WITH", None, t.line, t.column)
        expr = self.parse_expression()
        if expr:
            n.add_child(expr)
        if self.match("KEYWORD", "as"):
            self.advance()
            if self.match("IDENTIFIER"):
                alias = self.advance()
                n.add_child(ASTNode("ALIAS", alias.value, alias.line, alias.column))
        if self.match("OPERATOR", ":"):
            self.advance()
        return n

    def parse_python_raise(self):
        t = self.advance()
        n = ASTNode("RAISE", None, t.line, t.column)
        if self.current_token() and not self.match("DELIMITER", ";") \
                and not self.match("OPERATOR", ":"):
            expr = self.parse_expression()
            if expr:
                n.add_child(expr)
        return n

    def parse_python_pass(self):
        t = self.advance()
        return ASTNode("PASS", None, t.line, t.column)

    def parse_python_yield(self):
        t = self.advance()
        n = ASTNode("YIELD", None, t.line, t.column)
        if self.current_token() and not self.match("DELIMITER", ";"):
            expr = self.parse_expression()
            if expr:
                n.add_child(expr)
        return n

    def parse_expression_statement(self):
        expr = self.parse_expression()
        if expr is None:
            return None
        node = ASTNode("EXPR_STMT", None, expr.line, expr.column)
        node.add_child(expr)
        if self.match("DELIMITER", ";"):
            self.advance()
        return node

    def parse_expr_or_decl(self):
        c_types = ["int", "float", "double", "char", "long", "short", "signed", "unsigned"]
        if self.current_token() and self.current_token().type == "KEYWORD" \
                and self.current_token().value in c_types:
            tt = self.advance()
            n = ASTNode("VAR_DECL", tt.value, tt.line, tt.column)
            if self.match("IDENTIFIER"):
                name = self.advance()
                vn = ASTNode("VARIABLE", name.value, name.line, name.column)
                if self.match("OPERATOR", "="):
                    self.advance()
                    expr = self.parse_expression()
                    if expr:
                        init = ASTNode("INITIALIZER")
                        init.add_child(expr)
                        vn.add_child(init)
                n.add_child(vn)
            return n
        return self.parse_expression()

    # ==================== EXPRESSION PARSING ====================

    def parse_expression(self):
        left = self.parse_ternary()
        if left is None:
            return None
        assign_ops = ["=", "+=", "-=", "*=", "/="]
        if self.current_token() and self.current_token().type == "OPERATOR" \
                and self.current_token().value in assign_ops:
            op = self.advance()
            right = self.parse_expression()
            node = ASTNode("ASSIGN", op.value, op.line, op.column)
            node.add_child(left)
            if right:
                node.add_child(right)
            return node
        return left

    def parse_ternary(self):
        left = self.parse_logical_or()
        if left and self.match("OPERATOR", "?"):
            self.advance()
            t_expr = self.parse_expression()
            self.expect("OPERATOR", ":")
            f_expr = self.parse_expression()
            node = ASTNode("TERNARY", "?:", left.line, left.column)
            node.add_child(left)
            if t_expr:
                node.add_child(t_expr)
            if f_expr:
                node.add_child(f_expr)
            return node
        return left

    def parse_logical_or(self):
        left = self.parse_logical_and()
        while self.current_token() and self.current_token().type in ("OPERATOR", "KEYWORD") \
                and self.current_token().value in ("||", "or"):
            op = self.advance()
            right = self.parse_logical_and()
            node = ASTNode("LOG_OR", op.value, op.line, op.column)
            node.add_child(left)
            if right:
                node.add_child(right)
            left = node
        return left

    def parse_logical_and(self):
        left = self.parse_equality()
        while self.current_token() and self.current_token().type in ("OPERATOR", "KEYWORD") \
                and self.current_token().value in ("&&", "and"):
            op = self.advance()
            right = self.parse_equality()
            node = ASTNode("LOG_AND", op.value, op.line, op.column)
            node.add_child(left)
            if right:
                node.add_child(right)
            left = node
        return left

    def parse_equality(self):
        left = self.parse_relational()
        while self.current_token() and self.current_token().type == "OPERATOR" \
                and self.current_token().value in ("==", "!="):
            op = self.advance()
            right = self.parse_relational()
            node = ASTNode("EQUALITY", op.value, op.line, op.column)
            node.add_child(left)
            if right:
                node.add_child(right)
            left = node
        return left

    def parse_relational(self):
        left = self.parse_additive()
        while self.current_token() and self.current_token().type == "OPERATOR" \
                and self.current_token().value in ("<", ">", "<=", ">="):
            op = self.advance()
            right = self.parse_additive()
            node = ASTNode("RELATIONAL", op.value, op.line, op.column)
            node.add_child(left)
            if right:
                node.add_child(right)
            left = node
        if self.match_any_keyword(["in", "is", "not"]):
            op_val = self.advance().value
            if op_val == "not" and self.match("KEYWORD", "in"):
                op_val = "not in"
                self.advance()
            elif op_val == "is" and self.match("KEYWORD", "not"):
                op_val = "is not"
                self.advance()
            right = self.parse_additive()
            node = ASTNode("RELATIONAL", op_val, left.line if left else 0, left.column if left else 0)
            node.add_child(left)
            if right:
                node.add_child(right)
            left = node
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.current_token() and self.current_token().type == "OPERATOR" \
                and self.current_token().value in ("+", "-"):
            op = self.advance()
            right = self.parse_multiplicative()
            node = ASTNode("BIN_OP", op.value, op.line, op.column)
            node.add_child(left)
            if right:
                node.add_child(right)
            left = node
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.current_token() and self.current_token().type == "OPERATOR" \
                and self.current_token().value in ("*", "/", "%", "//"):
            op = self.advance()
            right = self.parse_unary()
            node = ASTNode("BIN_OP", op.value, op.line, op.column)
            node.add_child(left)
            if right:
                node.add_child(right)
            left = node
        return left

    def parse_unary(self):
        if self.current_token() and self.current_token().type == "OPERATOR" \
                and self.current_token().value in ("+", "-", "!", "~", "*", "&"):
            op = self.advance()
            operand = self.parse_unary()
            node = ASTNode("UNARY", op.value, op.line, op.column)
            if operand:
                node.add_child(operand)
            return node
        if self.match("KEYWORD", "not"):
            op = self.advance()
            operand = self.parse_unary()
            node = ASTNode("UNARY", "not", op.line, op.column)
            if operand:
                node.add_child(operand)
            return node
        if self.match("KEYWORD", "sizeof"):
            op = self.advance()
            node = ASTNode("SIZEOF", None, op.line, op.column)
            if self.match("DELIMITER", "("):
                self.advance()
                expr = self.parse_expression()
                if expr:
                    node.add_child(expr)
                self.expect("DELIMITER", ")")
            return node
        if self.current_token() and self.current_token().type == "OPERATOR" \
                and self.current_token().value in ("++", "--"):
            op = self.advance()
            operand = self.parse_unary()
            node = ASTNode("PREFIX", op.value, op.line, op.column)
            if operand:
                node.add_child(operand)
            return node
        return self.parse_postfix()

    def parse_postfix(self):
        left = self.parse_primary()
        if left is None:
            return None
        while self.current_token():
            if self.match("DELIMITER", "("):
                self.advance()
                call = ASTNode("CALL", None, left.line, left.column)
                call.add_child(left)
                args = ASTNode("ARGS")
                if not self.match("DELIMITER", ")"):
                    arg = self.parse_expression()
                    if arg:
                        args.add_child(arg)
                    while self.match("DELIMITER", ","):
                        self.advance()
                        arg = self.parse_expression()
                        if arg:
                            args.add_child(arg)
                call.add_child(args)
                self.expect("DELIMITER", ")")
                left = call
                continue
            if self.match("DELIMITER", "["):
                self.advance()
                acc = ASTNode("INDEX", None, left.line, left.column)
                acc.add_child(left)
                idx = self.parse_expression()
                if idx:
                    acc.add_child(idx)
                self.expect("DELIMITER", "]")
                left = acc
                continue
            if self.match("DELIMITER", "."):
                self.advance()
                mem = ASTNode("DOT", None, left.line, left.column)
                mem.add_child(left)
                if self.match("IDENTIFIER"):
                    m = self.advance()
                    mem.add_child(ASTNode("MEMBER", m.value, m.line, m.column))
                left = mem
                continue
            if self.match("OPERATOR", "->"):
                self.advance()
                arr = ASTNode("ARROW", None, left.line, left.column)
                arr.add_child(left)
                if self.match("IDENTIFIER"):
                    m = self.advance()
                    arr.add_child(ASTNode("MEMBER", m.value, m.line, m.column))
                left = arr
                continue
            if self.current_token() and self.current_token().type == "OPERATOR" \
                    and self.current_token().value in ("++", "--"):
                op = self.advance()
                node = ASTNode("POSTFIX", op.value, op.line, op.column)
                node.add_child(left)
                left = node
                continue
            break
        return left

    def parse_primary(self):
        token = self.current_token()
        if token is None:
            return None
        if token.type == "INTEGER":
            self.advance()
            return ASTNode("INT", token.value, token.line, token.column)
        if token.type == "FLOAT":
            self.advance()
            return ASTNode("FLOAT", token.value, token.line, token.column)
        if token.type == "STRING":
            self.advance()
            return ASTNode("STRING", token.value, token.line, token.column)
        if token.type == "KEYWORD" and token.value in ("True", "False"):
            self.advance()
            return ASTNode("BOOL", token.value, token.line, token.column)
        if token.type == "KEYWORD" and token.value == "None":
            self.advance()
            return ASTNode("NONE", token.value, token.line, token.column)
        if token.type == "IDENTIFIER":
            self.advance()
            return ASTNode("ID", token.value, token.line, token.column)
        if token.type == "KEYWORD" and token.value in ("print", "input"):
            self.advance()
            return ASTNode("ID", token.value, token.line, token.column)
        if self.match("DELIMITER", "("):
            self.advance()
            expr = self.parse_expression()
            self.expect("DELIMITER", ")")
            if expr:
                g = ASTNode("GROUP", None, token.line, token.column)
                g.add_child(expr)
                return g
            return None
        if self.match("DELIMITER", "["):
            self.advance()
            n = ASTNode("LIST", None, token.line, token.column)
            if not self.match("DELIMITER", "]"):
                elem = self.parse_expression()
                if elem:
                    n.add_child(elem)
                while self.match("DELIMITER", ","):
                    self.advance()
                    if self.match("DELIMITER", "]"):
                        break
                    elem = self.parse_expression()
                    if elem:
                        n.add_child(elem)
            self.expect("DELIMITER", "]")
            return n
        return None


# ==================== DISPLAY AST ====================
def display_ast(node, indent=0, is_last=True, prefix=""):
    if indent == 0:
        connector = ""
        new_prefix = ""
    else:
        connector = "└── " if is_last else "├── "
        new_prefix = prefix + ("    " if is_last else "│   ")

    val = f" : {node.value}" if node.value else ""
    loc = f"  [Ln {node.line} Col {node.column}]" if node.line > 0 else ""
    print(f"  {prefix}{connector}{node.type}{val}{loc}")

    for i, child in enumerate(node.children):
        display_ast(child, indent + 1, (i == len(node.children) - 1), new_prefix)


def count_by_type(node, counts=None):
    if counts is None:
        counts = {}
    counts[node.type] = counts.get(node.type, 0) + 1
    for child in node.children:
        count_by_type(child, counts)
    return counts


# ==================== DISPLAY RESULTS ====================
def display_results(ast, errors, tokens, source_name="input"):
    print()
    print("+" + "=" * 68 + "+")
    print("|" + "  SYNTAX ANALYZER OUTPUT".center(68) + "|")
    print("|" + f"  Source: {source_name}".center(68) + "|")
    print("+" + "=" * 68 + "+")

    # --- Tokens ---
    print()
    print("  " + "-" * 56)
    print("  PHASE 1: TOKENS FROM LEXER")
    print("  " + "-" * 56)
    print(f"  | {'TYPE':<16} | {'VALUE':<20} | {'LOCATION':<12} |")
    print("  " + "-" * 56)
    count = 0
    for t in tokens:
        if t.type in ("NEWLINE", "COMMENT"):
            continue
        print(f"  | {t.type:<16} | {t.value:<20} | Ln {t.line:<3} Col {t.column:<3}|")
        count += 1
    print("  " + "-" * 56)
    print(f"  Total tokens fed to parser: {count}")

    # --- Errors ---
    if errors:
        print()
        print("  " + "-" * 56)
        print(f"  SYNTAX ERRORS: {len(errors)}")
        print("  " + "-" * 56)
        for err in errors:
            print(f"  {err}")

    # --- AST ---
    print()
    print("  " + "=" * 56)
    print("  PHASE 2: ABSTRACT SYNTAX TREE (AST)")
    print("  " + "=" * 56)
    print()
    display_ast(ast)

    # --- Summary ---
    total = ast.count_nodes()
    nc = count_by_type(ast)
    print()
    print("+" + "=" * 68 + "+")
    print(f"| {'PARSE SUMMARY':<66} |")
    print("+" + "-" * 68 + "+")
    status = "FAILED (errors found)" if errors else "SUCCESS"
    print(f"|   {'Status':<20} : {status:<45} |")
    print(f"|   {'AST Nodes':<20} : {total:<45} |")
    print(f"|   {'Errors':<20} : {len(errors):<45} |")
    print("+" + "-" * 68 + "+")
    print(f"| {'NODE TYPE BREAKDOWN':<66} |")
    print("+" + "-" * 68 + "+")
    for ntype, c in sorted(nc.items()):
        print(f"|   {ntype:<20} : {c:<45} |")
    print("+" + "=" * 68 + "+")


# ==================== MAIN ====================
def main():
    if len(sys.argv) >= 2:
        # ---------- FILE MODE ----------
        filename = sys.argv[1]
        try:
            with open(filename, 'r') as f:
                source = f.read()
            print(f"\n  [*] Reading file: {filename}")
        except FileNotFoundError:
            print(f"\n  [ERROR] File '{filename}' not found!")
            sys.exit(1)

        lexer = Lexer(source)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        ast = parser.parse()
        display_results(ast, parser.errors, tokens, filename)

    else:
        # ---------- INTERACTIVE MODE ----------
        print()
        print("+" + "=" * 52 + "+")
        print("|" + "  SYNTAX ANALYZER - Python Edition".center(52) + "|")
        print("|" + "  by Chandresh (RA2311003050021)".center(52) + "|")
        print("+" + "=" * 52 + "+")
        print()
        print("  Choose an option:")
        print("  [1] Enter code manually")
        print("  [2] Analyze a file")
        print("  [3] Run demo with sample C code")
        print("  [0] Exit")
        print()

        choice = input("  Enter choice (0-3): ").strip()

        if choice == '1':
            print("\n  Enter your code (type 'END' on a new line to finish):\n")
            lines = []
            while True:
                line = input()
                if line.strip() == 'END':
                    break
                lines.append(line)
            source = '\n'.join(lines)

            lexer = Lexer(source)
            tokens = lexer.tokenize()
            parser = Parser(tokens)
            ast = parser.parse()
            display_results(ast, parser.errors, tokens, "manual input")

        elif choice == '2':
            filename = input("\n  Enter file path: ").strip()
            try:
                with open(filename, 'r') as f:
                    source = f.read()
            except FileNotFoundError:
                print(f"\n  [ERROR] File '{filename}' not found!")
                sys.exit(1)

            lexer = Lexer(source)
            tokens = lexer.tokenize()
            parser = Parser(tokens)
            ast = parser.parse()
            display_results(ast, parser.errors, tokens, filename)

        elif choice == '3':
            sample_code = '''#include <stdio.h>

// Sample program
int main() {
    int x = 10;
    float pi = 3.14;
    char *msg = "Hello, World!";

    if (x >= 5 && pi != 0) {
        printf("%s\\n", msg);
        x++;
    }

    /* Multi-line
       comment */
    return 0;
}'''
            print("\n  [*] Running demo with sample C code...\n")
            print("  --- SOURCE CODE ---")
            for i, line in enumerate(sample_code.split('\n'), 1):
                print(f"  {i:>3} | {line}")
            print("  --- END SOURCE ---")

            lexer = Lexer(sample_code)
            tokens = lexer.tokenize()
            parser = Parser(tokens)
            ast = parser.parse()
            display_results(ast, parser.errors, tokens, "demo_sample.c")

        elif choice == '0':
            print("\n  Goodbye!\n")
            sys.exit(0)

        else:
            print("\n  [ERROR] Invalid choice!")
            sys.exit(1)


if __name__ == "__main__":
    main()
