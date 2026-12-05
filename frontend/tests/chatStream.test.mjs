import test from 'node:test';
import assert from 'node:assert/strict';
import { readChatStream } from '../.test-build/api/chatStream.js';
import { applyChatEvent, recoverStoredMessage } from '../.test-build/chatState.js';

const ids = { request_id: 'request-a', conversation_id: 'conversation-a' };
const event = (type, extra = {}) => ({ ...ids, type, ...extra });
const frame = (type, extra) => `data: ${JSON.stringify(event(type, extra))}\n\n`;

function byteStream(text, sizes = [1]) {
  const bytes = new TextEncoder().encode(text);
  let index = 0, chunk = 0;
  return new ReadableStream({
    pull(controller) {
      if (index >= bytes.length) { controller.close(); return; }
      const size = sizes[chunk++ % sizes.length];
      controller.enqueue(bytes.slice(index, index += size));
    },
  });
}

test('handles split Chinese UTF-8, CRLF, comments and multiple events', async () => {
  const text = ': keep-alive\r\n\r\n' + frame('start') +
    frame('progress', { step_id: 'm-1', label: '查询知识库', status: 'running' }) +
    frame('progress', { step_id: 'm-1', label: '查询知识库', status: 'completed' }) +
    frame('reply', { reply: '你好，中文回复\n下一行' }) + frame('done');
  for (const sizes of [[1], [2, 7, 3], [100_000]]) {
    const events = [];
    await readChatStream(byteStream(text.replaceAll('\n', '\r\n').replaceAll('\r\r\n', '\r\n'), sizes), item => events.push(item));
    assert.deepEqual(events.map(item => item.type), ['start', 'progress', 'progress', 'reply', 'done']);
    assert.equal(events[3].reply, '你好，中文回复\n下一行');
  }
});

test('supports multiline SSE data and lone CR line boundaries', async () => {
  const reply = JSON.stringify(event('reply', { reply: '多行 data' }));
  const position = reply.indexOf('"type"');
  const multiline = 'data: ' + reply.slice(0, position) + '\ndata: ' + reply.slice(position) + '\n\n';
  const events = [];
  await readChatStream(byteStream(frame('start') + multiline + frame('done')), item => events.push(item));
  assert.equal(events[1].reply, '多行 data');
  await readChatStream(byteStream((frame('start') + frame('reply', { reply: 'x' }) + frame('done')).replaceAll('\n', '\r')), () => {});
});

test('rejects EOF before terminal status even if answer was received', async () => {
  const events = [];
  await assert.rejects(readChatStream(byteStream(frame('start') + frame('reply', { reply: '回答' })), item => events.push(item)), /未收到完成状态/);
  assert.equal(events.at(-1).reply, '回答');
});

test('rejects invalid frames, missing start, mismatched IDs and done without reply', async () => {
  for (const text of [
    frame('start') + 'data: nope\n\n',
    frame('reply', { reply: 'x' }),
    frame('start') + `data: ${JSON.stringify({ ...event('reply', { reply: 'x' }), request_id: 'wrong' })}\n\n`,
    frame('start') + frame('done'),
    frame('start') + frame('progress', { label: '缺少 id', status: 'running' }),
  ]) await assert.rejects(readChatStream(byteStream(text), () => {}));
});

test('reports terminal application errors without retrying or losing prior answer', async () => {
  const events = [];
  await assert.rejects(readChatStream(byteStream(frame('start') + frame('reply', { reply: '已生成' }) + frame('error', { message: '执行失败' })), item => events.push(item)), /执行失败/);
  assert.deepEqual(events.map(item => item.type), ['start', 'reply', 'error']);
});

test('updates the same progress step and preserves reply through a memory warning', () => {
  let message = { id: 'local-a', role: 'assistant', content: '', progress: [], status: 'running' };
  message = applyChatEvent(message, event('progress', { step_id: 'save', label: '处理记忆', status: 'running' }));
  message = applyChatEvent(message, event('reply', { reply: '完整答案' }));
  message = applyChatEvent(message, event('progress', { step_id: 'save', label: '处理记忆', status: 'failed', message: '写入失败' }));
  message = applyChatEvent(message, event('done'));
  assert.equal(message.content, '完整答案');
  assert.equal(message.progress.length, 1);
  assert.equal(message.progress[0].status, 'failed');
  assert.equal(message.status, 'completed');
});

test('reload recovers in-flight messages as interrupted and accepts old history', () => {
  const recovered = recoverStoredMessage({ id: 'a', role: 'assistant', content: '已有答案', status: 'running', progress: [{ id: 'save', label: '处理记忆', status: 'running' }] });
  assert.equal(recovered.status, 'interrupted');
  assert.equal(recovered.progress[0].status, 'failed');
  assert.equal(recovered.content, '已有答案');
  assert.deepEqual(recoverStoredMessage({ id: 'old', role: 'user', content: '旧消息' }), { id: 'old', role: 'user', content: '旧消息' });
  assert.equal(recoverStoredMessage({ id: 'bad' }), null);
});

test('reader errors report interruption, and done cancels remaining stream work', async () => {
  const broken = new ReadableStream({ pull(controller) { controller.error(new Error('socket failed')); } });
  await assert.rejects(readChatStream(broken, () => {}), /连接中断/);
  let cancelled = false;
  const terminal = new ReadableStream({
    start(controller) { controller.enqueue(new TextEncoder().encode(frame('start') + frame('reply', { reply: 'x' }) + frame('done'))); },
    cancel() { cancelled = true; },
  });
  await readChatStream(terminal, () => {});
  assert.equal(cancelled, true);
});
