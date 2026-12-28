import assert from 'node:assert/strict';
import {resolveObjectURL} from 'node:buffer';
import test from 'node:test';
import {figureUrl, paperUrl} from '../agent-harness/cli_anything/papercard/resources/paper-links.mjs';

test('paper links keep known revisions without appending an unknown or custom label', () => {
  const id = '0000.00001';
  const source = 'https://arxiv.org/html/' + id;
  assert.equal(paperUrl(id, 'v2 · 来源导入'), source + 'v2');
  assert.equal(paperUrl(id, 'v5'), source + 'v5');
  assert.equal(paperUrl(id, '版本未知 · 来源导入'), source);
  assert.equal(paperUrl(id, 'author copy'), source);
});

test('the full-size link resolves to the embedded PNG without a sibling file or network', async () => {
  const png = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYGgAAACEAIHJde6SAAAAAElFTkSuQmCC';
  const href = figureUrl('data:image/png;base64,' + png);
  try {
    const blob = resolveObjectURL(href);
    assert.equal(blob.type, 'image/png');
    assert.deepEqual(Buffer.from(await blob.arrayBuffer()), Buffer.from(png, 'base64'));
  } finally {
    URL.revokeObjectURL(href);
  }
  assert.equal(resolveObjectURL(href), undefined);
});
