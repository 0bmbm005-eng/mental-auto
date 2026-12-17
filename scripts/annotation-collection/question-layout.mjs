/** Shared collection layout, including the non-submitting check mode. */
export function applyQuestionLayout(html){
 if(html.includes('id="question-label"'))return html;
 const heading='<h1 id="question"></h1>',sentence='<p id="full-sentence"></p>';
 if(!html.includes(heading)||!html.includes(sentence))throw Error('Question layout anchors missing');
 return html.replace(heading,'').replace(sentence,sentence+'<h2 id="question-label" class="context-heading">問題</h2>'+heading)
  .replace('</style>','#question-label{margin:24px 0 10px}#question{margin:0;font-size:clamp(21px,4.4vw,27px);line-height:1.7;overflow-wrap:anywhere;text-decoration-line:underline;text-decoration-color:#d93025;text-decoration-thickness:2px;text-underline-offset:.22em;text-decoration-skip-ink:auto}</style>');
}
