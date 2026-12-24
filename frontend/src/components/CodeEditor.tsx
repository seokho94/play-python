import { indentWithTab } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { HighlightStyle, indentUnit, syntaxHighlighting } from "@codemirror/language";
import { Compartment, EditorState, Prec, StateEffect, StateField } from "@codemirror/state";
import {
  Decoration,
  type DecorationSet,
  EditorView,
  MatchDecorator,
  ViewPlugin,
  type ViewUpdate,
  keymap,
} from "@codemirror/view";
import { tags as t } from "@lezer/highlight";
import { basicSetup } from "codemirror";
import { useEffect, useRef } from "react";

interface Props {
  value: string;
  onChange: (value: string) => void;
  onRun: () => void;
  /** Ctrl+Shift+Enter(macOS Cmd+Shift+Enter) */
  onSubmit: () => void;
  /** 에러 줄(1부터). 바뀔 때마다 errorKey도 바꿔야 다시 표시한다. */
  errorLine: number | null;
  errorKey: number;
  /** 읽기 전용(M20 예측 스테이지: 답하기 전에는 고칠 수 없다) */
  readOnly?: boolean;
}

// 어두운 편집기 테마(M7 정의서 4절). 색은 tokens.css 변수만 쓴다
const editorTheme = EditorView.theme(
  {
    "&": { backgroundColor: "var(--surface)", color: "var(--text)", fontSize: "var(--size-code)" },
    ".cm-content": { caretColor: "var(--gold)", fontFamily: "var(--font-code)", padding: "var(--space-2) 0" },
    ".cm-scroller": { fontFamily: "var(--font-code)", lineHeight: "var(--leading-body)" },
    ".cm-cursor, .cm-dropCursor": { borderLeftColor: "var(--gold)", borderLeftWidth: "2px" },
    "&.cm-focused .cm-selectionBackground, .cm-selectionBackground, ::selection": {
      backgroundColor: "var(--code-selection) !important",
    },
    ".cm-gutters": { backgroundColor: "var(--bg)", color: "var(--muted)", borderRight: "1px solid var(--border)" },
    // 선택은 글자 뒤 층이라 불투명한 커서 줄이 덮는다. 반투명으로 둔다(M14)
    ".cm-activeLine": { backgroundColor: "var(--code-active-line)" },
    ".cm-activeLineGutter": { backgroundColor: "var(--surface-2)", color: "var(--text)" },
    ".cm-matchingBracket": { backgroundColor: "var(--border)", outline: "1px solid var(--border-strong)" },
    "&.cm-focused": { outline: "none" },
    ".cm-tooltip": { backgroundColor: "var(--surface-2)", border: "1px solid var(--border-strong)" },
  },
  { dark: true },
);

const highlight = HighlightStyle.define([
  { tag: [t.keyword, t.controlKeyword, t.operatorKeyword, t.definitionKeyword, t.bool, t.null], color: "var(--code-keyword)" },
  { tag: [t.string, t.special(t.string)], color: "var(--code-string)" },
  { tag: [t.number], color: "var(--code-number)" },
  { tag: [t.comment, t.lineComment], color: "var(--code-comment)", fontStyle: "italic" },
  { tag: [t.function(t.definition(t.variableName)), t.function(t.variableName)], color: "var(--code-def)" },
  { tag: [t.self], color: "var(--bonus)" },
]);

// 빈칸(___) 표시(M20, FR-LRN-05). 색은 global CSS의 .cm-blank가 정한다
const blankMatcher = new MatchDecorator({ regexp: /___/g, decoration: Decoration.mark({ class: "cm-blank" }) });
const blankHighlight = ViewPlugin.fromClass(
  class {
    decorations: DecorationSet;
    constructor(view: EditorView) {
      this.decorations = blankMatcher.createDeco(view);
    }
    update(update: ViewUpdate) {
      this.decorations = blankMatcher.updateDeco(update, this.decorations);
    }
  },
  { decorations: (plugin) => plugin.decorations },
);

function readOnlyExtensions(readOnly: boolean) {
  return [EditorState.readOnly.of(readOnly), EditorView.editable.of(!readOnly)];
}

const setErrorLine = StateEffect.define<number | null>();
const errorLineMark = Decoration.line({ class: "cm-error-line" });

// 에러 줄 배경. 코드를 고치면 지운다(M2 정의서 5.10절).
const errorLineField = StateField.define<DecorationSet>({
  create: () => Decoration.none,
  update(decorations, tr) {
    let next = tr.docChanged ? Decoration.none : decorations.map(tr.changes);
    for (const effect of tr.effects) {
      if (effect.is(setErrorLine)) {
        const line = effect.value;
        next =
          line !== null && line >= 1 && line <= tr.state.doc.lines
            ? Decoration.set([errorLineMark.range(tr.state.doc.line(line).from)])
            : Decoration.none;
      }
    }
    return next;
  },
  provide: (field) => EditorView.decorations.from(field),
});

export function CodeEditor({ value, onChange, onRun, onSubmit, errorLine, errorKey, readOnly = false }: Props) {
  const hostRef = useRef<HTMLDivElement>(null);
  const readOnlyRef = useRef(new Compartment());
  const viewRef = useRef<EditorView | null>(null);
  const onChangeRef = useRef(onChange);
  const onRunRef = useRef(onRun);
  const onSubmitRef = useRef(onSubmit);

  useEffect(() => {
    onChangeRef.current = onChange;
    onRunRef.current = onRun;
    onSubmitRef.current = onSubmit;
  }, [onChange, onRun, onSubmit]);

  // 편집기는 한 번만 만든다. 이후 값은 아래 effect로 맞춘다.
  useEffect(() => {
    if (!hostRef.current) return;
    const view = new EditorView({
      parent: hostRef.current,
      state: EditorState.create({
        doc: value,
        extensions: [
          // basicSetup의 Mod-Enter(빈 줄 넣기)보다 실행·제출이 먼저다
          Prec.highest(
            keymap.of([
              {
                key: "Mod-Enter",
                run: () => {
                  onRunRef.current();
                  return true;
                },
              },
              {
                key: "Shift-Mod-Enter",
                run: () => {
                  onSubmitRef.current();
                  return true;
                },
              },
            ]),
          ),
          basicSetup,
          editorTheme,
          syntaxHighlighting(highlight),
          keymap.of([indentWithTab]),
          python(),
          indentUnit.of("    "),
          EditorState.tabSize.of(4),
          errorLineField,
          blankHighlight,
          readOnlyRef.current.of(readOnlyExtensions(readOnly)),
          EditorView.updateListener.of((update) => {
            if (update.docChanged) onChangeRef.current(update.state.doc.toString());
          }),
        ],
      }),
    });
    viewRef.current = view;
    return () => {
      view.destroy();
      viewRef.current = null;
    };
    // value는 처음 값만 쓴다
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 밖에서 값이 바뀌면(처음 코드로) 편집기에 반영한다
  useEffect(() => {
    const view = viewRef.current;
    if (view && view.state.doc.toString() !== value) {
      view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: value } });
    }
  }, [value]);

  useEffect(() => {
    viewRef.current?.dispatch({ effects: setErrorLine.of(errorLine) });
  }, [errorLine, errorKey]);

  useEffect(() => {
    viewRef.current?.dispatch({ effects: readOnlyRef.current.reconfigure(readOnlyExtensions(readOnly)) });
  }, [readOnly]);

  return <div className={readOnly ? "code-editor read-only" : "code-editor"} ref={hostRef} />;
}
