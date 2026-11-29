"""Ponto de implementação das regras declarativas do enunciado."""

import load_previous
from ast_nodes import (BinaryExpr, BinaryOperator, BoolLiteral, CallExpr, IdentifierExpr, TypeName, UnaryExpr, UnaryOperator)
from patterns import (COND, EFFECT, IMM12, POW2, REG, Args, Need, Pattern, Rule, imm12, neg_imm12, pow2, signed_literal)

def is_signed_literal(node):
    """Literal inteiro com sinal"""
    return signed_literal(node) is not None

def is_bool(node):
    """Expressão booleana"""
    return node.metadata.get("type") is TypeName.BOOL

def returns_value(node):
    """Chamada de função não void"""
    return node.metadata.get("type") is not TypeName.VOID

TWO_REGS = (Need(REG), Need(REG))
TWO_CONDS = (Need(COND), Need(COND))

def catalogue():
    rules = [];

    rules.append(
        Rule(
            name="literal_inteiro",
            result=REG,
            pattern=Pattern(
                predicate=is_signed_literal
            ),
            cost=1,
            action="emitir_literal_inteiro"
        )
    )

    rules.append(
        Rule(
            name="literal_booleano",
            result=REG,
            pattern=Pattern(
                BoolLiteral
            ),
            cost=1,
            action="emitir_literal_booleano"
        )
    )

    rules.append(
        Rule(
            name="identificador",
            result=REG,
            pattern=Pattern(
                IdentifierExpr
            ),
            cost=0,
            action="emitir_identificador"
        )
    )

    rules.append(
        Rule(
            name="literal_imm12",
            result=IMM12,
            pattern=Pattern(
                predicate=imm12
            ),
            cost=0,
            action="emitir_imm12"
        )
    )

    rules.append(
        Rule(
            name="literal_pow2",
            result=POW2,
            pattern=Pattern(
                predicate=pow2
            ),
            cost=0,
            action="emitir_pow2"
        )
    )

    rules.append(
        Rule(
            name="soma",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.ADD,
                children=TWO_REGS
            ),
            cost=1,
            action="emitir_soma"
        )
    )

    rules.append(
        Rule(
            name="subtracao",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.SUBTRACT,
                children=TWO_REGS
            ),
            cost=1,
            action="emitir_subtracao"
        )
    )

    rules.append(
        Rule(
            name="multiplicacao",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.MULTIPLY,
                children=TWO_REGS
            ),
            cost=1,
            action="emitir_multiplicacao"
        )
    )

    rules.append(
        Rule(
            name="divisao",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.DIVIDE,
                children=TWO_REGS
            ),
            cost=1,
            action="emitir_divisao"
        )
    )

    rules.append(
        Rule(
            name="resto",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.REMAINDER,
                children=TWO_REGS
            ),
            cost=1,
            action="emitir_resto"
        )
    )

    rules.append(
        Rule(
            name="neagacao_aritmetica",
            result=REG,
            pattern=Pattern(
                kind=UnaryExpr,
                operator=UnaryOperator.NEGATE,
                children=(Need(REG),)
            ),
            cost=1,
            action="emitir_negacao_aritmetica"
        )
    )

    rules.append(
        Rule(
            name="soma_imediato_direita",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.ADD,
                children=(Need(REG), Need(IMM12))
            ),
            cost=1,
            action="emitir_soma_imediato_direita"
        )
    )

    rules.append(
        Rule(
            name="soma_imediato_esquerda",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.ADD,
                children=(Need(IMM12), Need(REG))
            ),
            cost=1,
            action="emitir_soma_imediato_esquerda"
        )
    )

    rules.append(
        Rule(
            name="subtracao_imediato",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.SUBTRACT,
                children=(
                    Need(REG),
                    Pattern(predicate=neg_imm12)
                )
            ),
            cost=1,
            action="emitir_subtracao_imediato"
        )
    )

    rules.append(
        Rule(
            name="multiplicacao_pow2_direita",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.MULTIPLY,
                children=(Need(REG), Need(POW2))
            ),
            cost=1,
            action="emitir_multiplicacao_pow2_direita"
        )
    )

    rules.append(
        Rule(
            name="multiplicacao_pow2_esquerda",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.MULTIPLY,
                children=(Need(POW2), Need(REG))
            ),
            cost=1,
            action="emitir_multiplicacao_pow2_esquerda"
        )
    )

    rules.append(
        Rule(
            name="meor",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.LESS,
                children=TWO_REGS
            ),
            cost=1,
            action="emitir_menor"
        )
    )

    rules.append(
        Rule(
            name="maior",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.GREATER,
                children=TWO_REGS
            ),
            cost=1,
            action="emitir_maior"
        )
    )

    rules.append(
        Rule(
            name="menor_igual",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.LESS_EQUAL,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_menor_igual"
        )
    )

    rules.append(
        Rule(
            name="maior_igual",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.GREATER_EQUAL,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_maior_igual"
        )
    )

    rules.append(
        Rule(
            name="igualdade",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.EQUAL,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_igualdade"
        )
    )

    rules.append(
        Rule(
            name="desigualdade",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.NOT_EQUAL,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_desigualdade"
        )
    )

    rules.append(
        Rule(
            name="menor_cond",
            result=COND,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.LESS,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_menor_cond"
        )
    )

    rules.append(
        Rule(
            name="maior_cond",
            result=COND,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.GREATER,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_maior_cond"
        )
    )

    rules.append(
        Rule(
            name="menor_igual_cond",
            result=COND,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.LESS_EQUAL,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_menor_igual_cond"
        )
    )

    rules.append(
        Rule(
            name="maior_igual_cond",
            result=COND,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.GREATER_EQUAL,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_maior_igual_cond"
        )
    )

    rules.append(
        Rule(
            name="igualdade_cond",
            result=COND,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.EQUAL,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_igualdade_cond"
        )
    )

    rules.append(
        Rule(
            name="desigualdade_cond",
            result=COND,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.NOT_EQUAL,
                children=TWO_REGS
            ),
            cost=2,
            action="emitir_desigualdade_cond"
        )
    )

    rules.append(
        Rule(
            name="negacao_logica_reg",
            result=REG,
            pattern=Pattern(
                kind=UnaryExpr,
                operator=UnaryOperator.NOT,
                children=(Need(REG),)
            ),
            cost=1,
            action="emitir_negacao_logica_reg"
        )
    )

    rules.append(
        Rule(
            name="negacao_logica_cond",
            result=COND,
            pattern=Pattern(
                kind=UnaryExpr,
                operator=UnaryOperator.NOT,
                children=(Need(COND),)
            ),
            cost=0,
            action="emitir_negacao_logica_cond"
        )
    )

    rules.append(
        Rule(
            name="e_cond",
            result=COND,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.LOGICAL_AND,
                children=TWO_CONDS
            ),
            cost=0,
            action="emitir_e_cond"
        )
    )

    rules.append(
        Rule(
            name="ou_cond",
            result=COND,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.LOGICAL_OR,
                children=TWO_CONDS
            ),
            cost=0,
            action="emitir_ou_cond"
        )
    )

    rules.append(
        Rule(
            name="e_reg",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.LOGICAL_AND,
                children=TWO_CONDS
            ),
            cost=3,
            action="emitir_e_reg"
        )
    )

    rules.append(
        Rule(
            name="ou_reg",
            result=REG,
            pattern=Pattern(
                kind=BinaryExpr,
                operator=BinaryOperator.LOGICAL_OR,
                children=TWO_CONDS
            ),
            cost=3,
            action="emitir_ou_reg"
        )
    )

    rules.append(
        Rule(
            name="literal_booleano_cond",
            result=COND,
            pattern=Pattern(BoolLiteral),
            cost=1,
            action="emitir_literal_booleano_cond"
        )
    )

    rules.append(
        Rule(
            name="identificador_cond",
            result=COND,
            pattern=Pattern(
                kind=IdentifierExpr,
                predicate=is_bool
            ),
            cost=2,
            action="emitir_identificador_cond"
        )
    )

    rules.append(
        Rule(
            name="chamada_reg",
            result=REG,
            pattern=Pattern(
                kind=CallExpr,
                children=(Args(REG),),
                predicate=returns_value
            ),
            cost=1,
            action="emitir_chamada_reg"
        )
    )

    rules.append(
        Rule(
            name="chamada_effect",
            result=EFFECT,
            pattern=Pattern(
                kind=CallExpr,
                children=(Args(REG),)
            ),
            cost=1,
            action="emitir_chamada_effect"
        )
    )

    rules.append(
        Rule(
            name="chamada_cond",
            result=COND,
            pattern=Pattern(
                kind=CallExpr,
                children=(Args(REG),),
                predicate=is_bool
            ),
            cost=3,
            action="emitir_chamada_cond"
        )
    )

    return rules