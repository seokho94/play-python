import { indentWithTab } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { indentUnit } from "@codemirror/language";
import { EditorState, Prec, StateEffect, StateField } from "@codemirror/state";
import { Decoration, type DecorationSet, EditorView, keymap } from "@codemirror/view";
import { basicSetup } from "codemirror";
import { useEffect, useRef } from "react";

interface Props {
  value: string;
  onChange: (value: string) => void;
  onRun: () => void;
  /** 에러 줄(1부터). 바뀔 때마다 errorKey도 바꿔야 다시 표시한다. */
  errorLine: number | null;
  errorKey: number;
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

export function CodeEditor({ value, onChange, onRun, errorLine, errorKey }: Props) {
  const hostRef = useRef<HTMLDivElement>(null);
  const viewRef = useRef<EditorView | null>(null);
  const onChangeRef = useRef(onChange);
  const onRunRef = useRef(onRun);

  useEffect(() => {
    onChangeRef.current = onChange;
    onRunRef.current = onRun;
  }, [onChange, onRun]);

  // 편집기는 한 번만 만든다. 이후 값은 아래 effect로 맞춘다.
  useEffect(() => {
    if (!hostRef.current) return;
    const view = new EditorView({
      parent: hostRef.current,
      state: EditorState.create({
        doc: value,
        extensions: [
          // basicSetup의 Mod-Enter(빈 줄 넣기)보다 실행이 먼저다
          Prec.highest(
            keymap.of([
              {
                key: "Mod-Enter",
                run: () => {
                  onRunRef.current();
                  return true;
                },
              },
            ]),
          ),
          basicSetup,
          keymap.of([indentWithTab]),
          python(),
          indentUnit.of("    "),
          EditorState.tabSize.of(4),
          errorLineField,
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

  return <div className="code-editor" ref={hostRef} />;
}
