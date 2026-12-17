// Reading context is separate from the existing tap-based answer controls.
const renderAnswer = render;
render = function () {
  renderAnswer();
  const input = packet.cases[state.index];
  const context = $('full-sentence');
  context.replaceChildren();
  if (!input) return;
  const chars = Array.from(input.source);
  const target = document.createElement('mark');
  target.textContent = chars.slice(input.target.start, input.target.end).join('');
  context.append(document.createTextNode(chars.slice(0, input.target.start).join('')),
    target, document.createTextNode(chars.slice(input.target.end).join('')));
};
render();
