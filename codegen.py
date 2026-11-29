import load_previous
from ast_nodes import (
    Assignment,
    Block,
    CallStmt,
    IfStmt,
    PrintStmt,
    ReturnStmt,
    StringLiteral,
    TypeName,
    VarDecl,
    WhileStmt,
)
from catalogue import catalogue
import ir as I
from ir import Context, FunctionIR, ProgramIR
from patterns import COND, EFFECT, REG, ResultClass, signed_literal
from selector import Selector


class CodeGenerator:

    def __init__(self, selector: Selector | None = None):
        self.selector = selector if selector is not None else Selector(catalogue())
        self.program_ir: ProgramIR | None = None
        self.ctx: Context | None = None
        self._table = None

    def generate(self, program) -> ProgramIR:
        self.program_ir = ProgramIR()
        self.ctx = None
        self._table = None

        for fn_decl in program.functions:
            fn_symbol = fn_decl.metadata["symbol"]
            fn_ir = FunctionIR(function=fn_symbol)
            self.program_ir.functions.append(fn_ir)
            self.ctx = Context(fn_ir, self.program_ir)

            for index, param in enumerate(fn_decl.parameters):
                param_symbol = param.metadata["symbol"]
                param_vreg = self.ctx.variable(param_symbol)
                self.ctx.emit(I.Param(param_vreg, index, origin=param.span))

            self.statement(fn_decl.body)

            if fn_symbol.type is TypeName.VOID:
                if not fn_ir.instructions or not isinstance(
                    fn_ir.instructions[-1], I.Return
                ):
                    self.ctx.emit(I.Return(None, origin=fn_decl.span))

        return self.program_ir

    def statement(self, node) -> None:
        if isinstance(node, Block):
            for stmt in node.statements:
                self.statement(stmt)

        elif isinstance(node, VarDecl):
            var_vreg = self.ctx.variable(node.metadata["symbol"])
            if node.initializer is not None:
                val_vreg = self.expression(node.initializer, REG)
                self.ctx.emit(I.Move(var_vreg, val_vreg, origin=node.span))

        elif isinstance(node, Assignment):
            target_vreg = self.ctx.variable(node.target.metadata["symbol"])
            val_vreg = self.expression(node.value, REG)
            self.ctx.emit(I.Move(target_vreg, val_vreg, origin=node.span))

        elif isinstance(node, CallStmt):
            self.expression(node.call, EFFECT)

        elif isinstance(node, IfStmt):
            then_label = self.ctx.label()
            end_label = self.ctx.label()
            else_label = self.ctx.label() if node.else_block is not None else end_label

            self.expression(
                node.condition,
                COND,
                true_label=then_label,
                false_label=else_label,
            )

            self.ctx.emit(I.LabelInstr(then_label, origin=node.span))
            self.statement(node.then_block)

            if node.else_block is not None:
                self.ctx.emit(I.Jump(end_label, origin=node.span))
                self.ctx.emit(I.LabelInstr(else_label, origin=node.span))
                self.statement(node.else_block)

            self.ctx.emit(I.LabelInstr(end_label, origin=node.span))

        elif isinstance(node, WhileStmt):
            head_label = self.ctx.label()
            body_label = self.ctx.label()
            exit_label = self.ctx.label()

            self.ctx.emit(I.LabelInstr(head_label, origin=node.span))
            self.expression(
                node.condition,
                COND,
                true_label=body_label,
                false_label=exit_label,
            )

            self.ctx.emit(I.LabelInstr(body_label, origin=node.span))
            self.statement(node.body)
            self.ctx.emit(I.Jump(head_label, origin=node.span))
            self.ctx.emit(I.LabelInstr(exit_label, origin=node.span))

        elif isinstance(node, ReturnStmt):
            if node.value is not None:
                val_vreg = self.expression(node.value, REG)
                self.ctx.emit(I.Return(val_vreg, origin=node.span))
            else:
                self.ctx.emit(I.Return(None, origin=node.span))

        elif isinstance(node, PrintStmt):
            for item in node.items:
                if isinstance(item, StringLiteral):
                    str_ref = self.ctx.string(item.value)
                    self.ctx.emit(I.PrintString(str_ref, origin=item.span))
                else:
                    val_vreg = self.expression(item, REG)
                    if item.metadata.get("type") is TypeName.BOOL:
                        self.ctx.emit(I.PrintBool(val_vreg, origin=item.span))
                    else:
                        self.ctx.emit(I.PrintInt(val_vreg, origin=item.span))

            newline_ref = self.ctx.string("\n")
            self.ctx.emit(I.PrintString(newline_ref, origin=node.span))

        else:
            raise TypeError(f"comando não suportado: {type(node).__name__}")

    def expression(
        self,
        node,
        result_class: ResultClass,
        true_label=None,
        false_label=None,
    ):
        self._table = self.selector.analyze(node)
        return self._emit_expr(node, result_class, true_label, false_label)

    def _emit_expr(
        self,
        node,
        result_class: ResultClass,
        true_label=None,
        false_label=None,
    ):
        span = getattr(node, "span", None)
        choice = (
            self._table.lookup(node, result_class)
            if self._table is not None
            else None
        )
        if choice is None:
            pos = (
                f"{span.start_line}:{span.start_column}"
                if span is not None
                else "posição desconhecida"
            )
            raise ValueError(
                f"sem cobertura para {type(node).__name__} ({result_class.name}) em {pos}"
            )

        action = choice.rule.action
        subs = choice.subproblems

        if action == "emitir_literal_inteiro":
            dst = self.ctx.temp()
            self.ctx.emit(I.Li(dst, signed_literal(node), origin=span))
            return dst

        if action == "emitir_literal_booleano":
            dst = self.ctx.temp()
            self.ctx.emit(I.Li(dst, 1 if node.value else 0, origin=span))
            return dst

        if action == "emitir_identificador":
            return self.ctx.variable(node.metadata["symbol"])

        if action == "emitir_literal_booleano_cond":
            target = true_label if node.value else false_label
            self.ctx.emit(I.Jump(target, origin=span))
            return None

        if action == "emitir_identificador_cond":
            vreg = self.ctx.variable(node.metadata["symbol"])
            self.ctx.emit(I.Bnez(vreg, true_label, origin=span))
            self.ctx.emit(I.Jump(false_label, origin=span))
            return None

        if action == "emitir_negacao_aritmetica":
            src = self._emit_expr(*subs[0])
            dst = self.ctx.temp()
            self.ctx.emit(I.Neg(dst, src, origin=span))
            return dst

        if action == "emitir_negacao_logica_reg":
            src = self._emit_expr(*subs[0])
            dst = self.ctx.temp()
            self.ctx.emit(I.Seqz(dst, src, origin=span))
            return dst

        if action == "emitir_negacao_logica_cond":
            self._emit_expr(
                subs[0][0],
                subs[0][1],
                true_label=false_label,
                false_label=true_label,
            )
            return None

        if action == "emitir_soma_imediato_direita":
            lhs = self._emit_expr(*subs[0])
            dst = self.ctx.temp()
            self.ctx.emit(I.Addi(dst, lhs, signed_literal(node.right), origin=span))
            return dst

        if action == "emitir_soma_imediato_esquerda":
            rhs = self._emit_expr(*subs[1])
            dst = self.ctx.temp()
            self.ctx.emit(I.Addi(dst, rhs, signed_literal(node.left), origin=span))
            return dst

        if action == "emitir_subtracao_imediato":
            lhs = self._emit_expr(*subs[0])
            dst = self.ctx.temp()
            self.ctx.emit(I.Addi(dst, lhs, -signed_literal(node.right), origin=span))
            return dst

        if action == "emitir_multiplicacao_pow2_direita":
            lhs = self._emit_expr(*subs[0])
            shift = signed_literal(node.right).bit_length() - 1
            dst = self.ctx.temp()
            self.ctx.emit(I.Slli(dst, lhs, shift, origin=span))
            return dst

        if action == "emitir_multiplicacao_pow2_esquerda":
            rhs = self._emit_expr(*subs[1])
            shift = signed_literal(node.left).bit_length() - 1
            dst = self.ctx.temp()
            self.ctx.emit(I.Slli(dst, rhs, shift, origin=span))
            return dst

        if action in (
            "emitir_soma",
            "emitir_subtracao",
            "emitir_multiplicacao",
            "emitir_divisao",
            "emitir_resto",
        ):
            lhs = self._emit_expr(*subs[0])
            rhs = self._emit_expr(*subs[1])
            dst = self.ctx.temp()
            inst_cls = {
                "emitir_soma": I.Add,
                "emitir_subtracao": I.Sub,
                "emitir_multiplicacao": I.Mul,
                "emitir_divisao": I.Div,
                "emitir_resto": I.Rem,
            }[action]
            self.ctx.emit(inst_cls(dst, lhs, rhs, origin=span))
            return dst

        if action in (
            "emitir_menor",
            "emitir_maior",
            "emitir_menor_igual",
            "emitir_maior_igual",
            "emitir_igualdade",
            "emitir_desigualdade",
        ):
            lhs = self._emit_expr(*subs[0])
            rhs = self._emit_expr(*subs[1])
            dst = self.ctx.temp()
            if action == "emitir_menor":
                self.ctx.emit(I.Slt(dst, lhs, rhs, origin=span))
            elif action == "emitir_maior":
                self.ctx.emit(I.Slt(dst, rhs, lhs, origin=span))
            elif action == "emitir_menor_igual":
                tmp = self.ctx.temp()
                self.ctx.emit(I.Slt(tmp, rhs, lhs, origin=span))
                self.ctx.emit(I.Seqz(dst, tmp, origin=span))
            elif action == "emitir_maior_igual":
                tmp = self.ctx.temp()
                self.ctx.emit(I.Slt(tmp, lhs, rhs, origin=span))
                self.ctx.emit(I.Seqz(dst, tmp, origin=span))
            elif action == "emitir_igualdade":
                tmp = self.ctx.temp()
                self.ctx.emit(I.Xor(tmp, lhs, rhs, origin=span))
                self.ctx.emit(I.Seqz(dst, tmp, origin=span))
            elif action == "emitir_desigualdade":
                tmp = self.ctx.temp()
                self.ctx.emit(I.Xor(tmp, lhs, rhs, origin=span))
                self.ctx.emit(I.Snez(dst, tmp, origin=span))
            return dst

        if action in (
            "emitir_menor_cond",
            "emitir_maior_cond",
            "emitir_menor_igual_cond",
            "emitir_maior_igual_cond",
            "emitir_igualdade_cond",
            "emitir_desigualdade_cond",
        ):
            lhs = self._emit_expr(*subs[0])
            rhs = self._emit_expr(*subs[1])
            if action == "emitir_igualdade_cond":
                self.ctx.emit(I.Beq(lhs, rhs, true_label, origin=span))
            elif action == "emitir_desigualdade_cond":
                self.ctx.emit(I.Bne(lhs, rhs, true_label, origin=span))
            elif action == "emitir_menor_cond":
                self.ctx.emit(I.Blt(lhs, rhs, true_label, origin=span))
            elif action == "emitir_maior_igual_cond":
                self.ctx.emit(I.Bge(lhs, rhs, true_label, origin=span))
            elif action == "emitir_maior_cond":
                self.ctx.emit(I.Blt(rhs, lhs, true_label, origin=span))
            elif action == "emitir_menor_igual_cond":
                self.ctx.emit(I.Bge(rhs, lhs, true_label, origin=span))
            self.ctx.emit(I.Jump(false_label, origin=span))
            return None

        if action == "emitir_e_cond":
            mid = self.ctx.label()
            self._emit_expr(
                subs[0][0], subs[0][1], true_label=mid, false_label=false_label
            )
            self.ctx.emit(I.LabelInstr(mid, origin=span))
            self._emit_expr(
                subs[1][0], subs[1][1], true_label=true_label, false_label=false_label
            )
            return None

        if action == "emitir_ou_cond":
            mid = self.ctx.label()
            self._emit_expr(
                subs[0][0], subs[0][1], true_label=true_label, false_label=mid
            )
            self.ctx.emit(I.LabelInstr(mid, origin=span))
            self._emit_expr(
                subs[1][0], subs[1][1], true_label=true_label, false_label=false_label
            )
            return None

        if action in ("emitir_e_reg", "emitir_ou_reg"):
            dst = self.ctx.temp()
            l_true = self.ctx.label()
            l_false = self.ctx.label()
            l_end = self.ctx.label()
            mid = self.ctx.label()

            if action == "emitir_e_reg":
                self._emit_expr(
                    subs[0][0], subs[0][1], true_label=mid, false_label=l_false
                )
            else:
                self._emit_expr(
                    subs[0][0], subs[0][1], true_label=l_true, false_label=mid
                )
            self.ctx.emit(I.LabelInstr(mid, origin=span))
            self._emit_expr(
                subs[1][0], subs[1][1], true_label=l_true, false_label=l_false
            )

            self.ctx.emit(I.LabelInstr(l_true, origin=span))
            self.ctx.emit(I.Li(dst, 1, origin=span))
            self.ctx.emit(I.Jump(l_end, origin=span))
            self.ctx.emit(I.LabelInstr(l_false, origin=span))
            self.ctx.emit(I.Li(dst, 0, origin=span))
            self.ctx.emit(I.LabelInstr(l_end, origin=span))
            return dst

        if action in ("emitir_chamada_reg", "emitir_chamada_effect", "emitir_chamada_cond"):
            fn_symbol = node.metadata["symbol"]
            arg_vregs = [self._emit_expr(arg, cls) for arg, cls in subs]
            if action == "emitir_chamada_effect":
                self.ctx.emit(I.Call(None, fn_symbol, arg_vregs, origin=span))
                return None
            dst = self.ctx.temp()
            self.ctx.emit(I.Call(dst, fn_symbol, arg_vregs, origin=span))
            if action == "emitir_chamada_cond":
                self.ctx.emit(I.Bnez(dst, true_label, origin=span))
                self.ctx.emit(I.Jump(false_label, origin=span))
                return None
            return dst

        raise ValueError(f"ação desconhecida no catálogo: {action}")