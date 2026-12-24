// The playground's editor: CodeMirror with Python, plus HTML highlighting inside
// t"..." templates. `npm run build` bundles it into docs/scripts/vendor/editor.js.
import { closeBrackets, closeBracketsKeymap } from "@codemirror/autocomplete";
import { defaultKeymap, history, historyKeymap, indentWithTab } from "@codemirror/commands";
import { pythonLanguage } from "@codemirror/lang-python";
import {
  bracketMatching, indentOnInput, indentUnit, Language, LanguageSupport, syntaxHighlighting, syntaxTree,
} from "@codemirror/language";
import { highlightSelectionMatches, searchKeymap } from "@codemirror/search";
import { EditorState, RangeSetBuilder } from "@codemirror/state";
import {
  Decoration, drawSelection, EditorView, highlightActiveLine, highlightActiveLineGutter, keymap, lineNumbers,
  ViewPlugin,
} from "@codemirror/view";
import { Parser } from "@lezer/common";
import { classHighlighter, tagHighlighter, tags } from "@lezer/highlight";

const PREFIX = /(?<![\w"'])([rR]?)[tT]([rR]?)(?=["'])/g;

// The Python grammar doesn't know template strings yet. They have the syntax of
// f-strings, so the parser reads each `t` prefix as an `f`; positions don't move.
class TemplateParser extends Parser {
  constructor(inner) {
    super();
    this.inner = inner;
  }

  createParse(input, fragments, ranges) {
    const text = input.read(0, input.length).replace(PREFIX, "$1f$2");
    return this.inner.createParse({
      length: input.length,
      lineChunks: false,
      chunk: (from) => text.slice(from),
      read: (from, to) => text.slice(from, to),
    }, fragments, ranges);
  }
}

const templatePython = new Language(pythonLanguage.data, new TemplateParser(pythonLanguage.parser), [], "python");

const callHighlighter = tagHighlighter([
  { tag: tags.function(tags.variableName), class: "tok-call" },
  { tag: tags.function(tags.propertyName), class: "tok-call" },
  { tag: tags.meta, class: "tok-meta" },
]);

const mark = (name) => Decoration.mark({ class: name });
const marks = {
  tag: mark("tok-tagName"),
  attribute: mark("tok-attributeName"),
  value: mark("tok-string"),
  punctuation: mark("tok-angleBracket"),
  comment: mark("tok-comment"),
  text: mark("tok-markup"),
  brace: mark("tok-brace"),
};
const TEXT = /<!--[^]*?(?:-->|$)|<\/?|[^<]+/y;
const TAG = /\s+|\/?>|=|["']|[^\s=>/"']+|[^]/y;

// The tokenizer in scripts/docs/highlight.py, for the editor.
function markup(text, offset, state, add) {
  let position = 0;
  while (position < text.length) {
    const from = offset + position;
    if (state === '"' || state === "'") {
      const end = text.indexOf(state, position);
      position = end < 0 ? text.length : end + 1;
      add(from, offset + position, marks.value);
      if (end >= 0) state = "tag";
      continue;
    }
    const pattern = state === "text" ? TEXT : TAG;
    pattern.lastIndex = position;
    const token = pattern.exec(text)[0];
    position += token.length;
    const to = offset + position;
    if (state === "text") {
      if (token.startsWith("<!--")) add(from, to, marks.comment);
      else if (token[0] === "<") {
        add(from, to, marks.punctuation);
        state = "open";
      } else add(from, to, marks.text);
    } else if (token.endsWith(">")) {
      add(from, to, marks.punctuation);
      state = "text";
    } else if (token === '"' || token === "'") {
      add(from, to, marks.value);
      state = token;
    } else if (/[^\s=/]/.test(token)) {
      add(from, to, state === "open" ? marks.tag : marks.attribute);
      state = "tag";
    }
  }
  return state;
}

function templates(view) {
  const found = [];
  const add = (from, to, decoration) => found.push([from, to, decoration]);
  for (const { from, to } of view.visibleRanges) {
    syntaxTree(view.state).iterate({
      from,
      to,
      enter(node) {
        if (node.name !== "FormatString") return;
        const source = view.state.sliceDoc(node.from, node.to);
        const [open, prefix, quote] = /^(\w*)("""|'''|"|')/.exec(source) ?? [""];
        if (!open || !/t/i.test(prefix)) return;
        let state = "text";
        let position = node.from + open.length;
        const gap = (end) => {
          if (end > position) state = markup(view.state.sliceDoc(position, end), position, state, add);
        };
        for (let child = node.node.firstChild; child; child = child.nextSibling) {
          if (child.name !== "FormatReplacement") continue;
          gap(child.from);
          if (state === "open") state = "tag";
          add(child.from, child.from + 1, marks.brace);
          if (view.state.sliceDoc(child.to - 1, child.to) === "}") add(child.to - 1, child.to, marks.brace);
          position = child.to;
        }
        gap(source.endsWith(quote) && source.length > open.length ? node.to - quote.length : node.to);
      },
    });
  }
  const builder = new RangeSetBuilder();
  let last = -1;
  for (const [from, to, decoration] of found.sort((a, b) => a[0] - b[0] || b[1] - a[1])) {
    if (from < last) continue; // a template two visible ranges share
    builder.add(from, to, decoration);
    last = to;
  }
  return builder.finish();
}

const templateHighlighting = ViewPlugin.fromClass(
  class {
    constructor(view) {
      this.decorations = templates(view);
    }

    update(update) {
      if (update.docChanged || update.viewportChanged || syntaxTree(update.startState) !== syntaxTree(update.state)) {
        this.decorations = templates(update.view);
      }
    }
  },
  { decorations: (plugin) => plugin.decorations },
);

export function createEditor({ parent, doc, label, onChange, onRun }) {
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc,
      extensions: [
        lineNumbers(),
        highlightActiveLineGutter(),
        history(),
        drawSelection(),
        indentOnInput(),
        bracketMatching(),
        closeBrackets(),
        highlightActiveLine(),
        highlightSelectionMatches(),
        indentUnit.of("    "),
        new LanguageSupport(templatePython),
        syntaxHighlighting(classHighlighter),
        syntaxHighlighting(callHighlighter),
        templateHighlighting,
        EditorView.contentAttributes.of({ "aria-label": label, spellcheck: "false" }),
        keymap.of([
          { key: "Mod-Enter", preventDefault: true, run: () => (onRun(), true) },
          ...closeBracketsKeymap, ...defaultKeymap, ...searchKeymap, ...historyKeymap, indentWithTab,
        ]),
        EditorView.updateListener.of((update) => {
          if (update.docChanged) onChange(view.state.doc.toString());
        }),
      ],
    }),
  });
  return {
    get value() {
      return view.state.doc.toString();
    },
    set value(text) {
      view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text }, scrollIntoView: true });
    },
    focus: () => view.focus(),
    destroy: () => view.destroy(),
  };
}
