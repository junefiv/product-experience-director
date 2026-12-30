#!/usr/bin/env node
/*
 * PXD Android runner: a minimal MCP stdio server (no npm dependencies) that lets an agent drive
 * an Android device through adb, by sight only. It exposes screen-level actions and NOTHING that
 * reads files, source code or arbitrary shell output — this is what makes Blind Context Isolation
 * enforceable: the synthetic-user agent is given only these tools.
 *
 * Env: ADB (path to adb), PXD_ANDROID_SERIAL (device serial), PXD_PROJECT_ROOT (default cwd).
 * Screenshots are written to the run named in <root>/.pxd/current-run (a path), under screenshots/<phase>/.
 */
'use strict';
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const ROOT = process.env.PXD_PROJECT_ROOT || process.cwd();

function adbPath() {
  if (process.env.ADB) return process.env.ADB;
  const sdk = process.env.ANDROID_HOME || process.env.ANDROID_SDK_ROOT ||
    (process.env.LOCALAPPDATA ? path.join(process.env.LOCALAPPDATA, 'Android', 'Sdk') : path.join(os.homedir(), 'Library', 'Android', 'sdk'));
  const exe = path.join(sdk, 'platform-tools', process.platform === 'win32' ? 'adb.exe' : 'adb');
  return fs.existsSync(exe) ? exe : 'adb';
}
const ADB = adbPath();

function adb(args, opts = {}) {
  const serial = process.env.PXD_ANDROID_SERIAL;
  const full = serial ? ['-s', serial, ...args] : args;
  return execFileSync(ADB, full, { maxBuffer: 64 * 1024 * 1024, timeout: opts.timeout || 20000, encoding: opts.binary ? undefined : 'utf8' });
}
const sh = (...a) => adb(['shell', ...a]);

function runDir() {
  const f = path.join(ROOT, '.pxd', 'current-run');
  if (fs.existsSync(f)) {
    const p = fs.readFileSync(f, 'utf8').trim();
    if (p) return path.isAbsolute(p) ? p : path.join(ROOT, p);
  }
  return path.join(ROOT, '.pxd', 'scratch');
}

function safeName(s, fallback) {
  const n = String(s || fallback).replace(/[^A-Za-z0-9._-]+/g, '-').replace(/^\.+/, '').slice(0, 80);
  return n || fallback;
}

let density = null;
function getDensity() {
  if (density) return density;
  try {
    const out = sh('wm', 'density');
    const m = out.match(/Override density: (\d+)/) || out.match(/Physical density: (\d+)/);
    density = m ? Number(m[1]) / 160 : 1;
  } catch { density = 1; }
  return density;
}

const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

/** screencap output as a PNG: foldables print a multi-display warning before the image. */
function cleanPng(data) {
  const buf = Buffer.from(data);
  const at = buf.indexOf(PNG_SIGNATURE);
  if (at < 0) throw new Error('screencap returned no image: ' + buf.slice(0, 200).toString('utf8').trim());
  return buf.subarray(at);
}

/** uiautomator says "dumped to" on success and "ERROR: could not get idle state" when the screen keeps moving. */
function dumpSucceeded(output) {
  const t = String(output || '').toLowerCase();
  return t.includes('dumped to') && !t.includes('error');
}

class NotIdle extends Error {}

function runDump(file) {
  // Remove the previous dump first: a failed dump writes nothing, and the old file would
  // otherwise be read back as if it were the current screen.
  try { sh('rm', '-f', file); } catch {}
  let output = '';
  try { output = sh('uiautomator', 'dump', file); } catch (e) { output = String(e.stdout || '') + String(e.stderr || '') + (e.message || ''); }
  if (!dumpSucceeded(output)) throw new NotIdle(output.trim());
  const xml = adb(['exec-out', 'cat', file]);
  if (!xml.includes('<hierarchy')) throw new NotIdle('no hierarchy written');
  return xml;
}

const NOT_IDLE_MESSAGE = 'The screen is still moving (for example videos playing), so its text and buttons cannot be read right now. ' +
  'Nothing is wrong with your action because of this. Take a screenshot to look at the screen instead.';

function dumpNodes() {
  const xml = runDump('/sdcard/pxd-ui.xml');
  return parseNodes(xml);
}

function parseNodes(xml) {
  const nodes = [];
  const re = /<node ([^>]*?)\/?>/g;
  let m;
  while ((m = re.exec(xml))) {
    const attrs = {};
    m[1].replace(/([\w-]+)="([^"]*)"/g, (_, k, v) => { attrs[k] = v.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#10;/g, ' '); });
    const b = (attrs.bounds || '').match(/\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]/);
    if (!b) continue;
    const [x1, y1, x2, y2] = b.slice(1).map(Number);
    nodes.push({
      text: attrs.text || '', desc: attrs['content-desc'] || '', id: (attrs['resource-id'] || '').split('/').pop(),
      cls: (attrs.class || '').split('.').pop(), clickable: attrs.clickable === 'true' || attrs['long-clickable'] === 'true',
      scrollable: attrs.scrollable === 'true', checked: attrs.checked === 'true', enabled: attrs.enabled !== 'false',
      focused: attrs.focused === 'true', editable: attrs.class === 'android.widget.EditText',
      x1, y1, x2, y2, cx: Math.round((x1 + x2) / 2), cy: Math.round((y1 + y2) / 2),
    });
  }
  return nodes;
}

function visibleList(nodes) {
  // What a person can see or touch: text, descriptions, and touchable things. No resource ids
  // (they are implementation detail a real user never sees).
  const out = [];
  for (const n of nodes) {
    if (n.x2 - n.x1 < 2 || n.y2 - n.y1 < 2) continue;
    const label = n.text || n.desc;
    if (!label && !n.clickable && !n.editable && !n.scrollable) continue;
    const kind = n.editable ? 'input' : n.clickable ? 'touchable' : n.scrollable ? 'scroll-area' : 'text';
    out.push(`${kind}${n.checked ? ' (on)' : ''}${n.enabled ? '' : ' (disabled)'}: "${label || '(no label)'}" at (${n.cx},${n.cy})`);
  }
  return out.join('\n') || '(nothing readable on screen)';
}

const TOOLS = [
  { name: 'devices', description: 'List connected Android devices.', inputSchema: { type: 'object', properties: {} } },
  { name: 'launch', description: 'Open an app by package name (as a user tapping its icon).', inputSchema: { type: 'object', properties: { package: { type: 'string' } }, required: ['package'] } },
  { name: 'screenshot', description: 'Look at the screen. Saves a PNG as evidence and returns it.', inputSchema: { type: 'object', properties: { name: { type: 'string', description: 'file name, e.g. step-03' }, phase: { type: 'string', enum: ['before', 'after'], default: 'before' }, return_image: { type: 'boolean', default: true } } } },
  { name: 'screen_text', description: 'Read what is visible on screen: texts, buttons and inputs with their tap coordinates.', inputSchema: { type: 'object', properties: {} } },
  { name: 'tap', description: 'Tap a point on the screen.', inputSchema: { type: 'object', properties: { x: { type: 'number' }, y: { type: 'number' } }, required: ['x', 'y'] } },
  { name: 'tap_text', description: 'Tap the visible element whose text or description contains this text.', inputSchema: { type: 'object', properties: { text: { type: 'string' }, index: { type: 'integer', default: 0 } }, required: ['text'] } },
  { name: 'long_press', description: 'Press and hold a point.', inputSchema: { type: 'object', properties: { x: { type: 'number' }, y: { type: 'number' }, ms: { type: 'integer', default: 800 } }, required: ['x', 'y'] } },
  { name: 'swipe', description: 'Swipe from one point to another (scrolling, next video...).', inputSchema: { type: 'object', properties: { x1: { type: 'number' }, y1: { type: 'number' }, x2: { type: 'number' }, y2: { type: 'number' }, ms: { type: 'integer', default: 300 } }, required: ['x1', 'y1', 'x2', 'y2'] } },
  { name: 'type_text', description: 'Type text into the focused field (ASCII only; adb cannot type Korean/emoji).', inputSchema: { type: 'object', properties: { text: { type: 'string' } }, required: ['text'] } },
  { name: 'press', description: 'Press a system key.', inputSchema: { type: 'object', properties: { key: { type: 'string', enum: ['back', 'home', 'enter', 'recent_apps', 'delete'] } }, required: ['key'] } },
  { name: 'wait', description: 'Wait, like a person waiting for something to load.', inputSchema: { type: 'object', properties: { seconds: { type: 'number', default: 2 } } } },
];

const KEYS = { back: 'KEYCODE_BACK', home: 'KEYCODE_HOME', enter: 'KEYCODE_ENTER', recent_apps: 'KEYCODE_APP_SWITCH', delete: 'KEYCODE_DEL' };
const text = (t) => ({ content: [{ type: 'text', text: String(t) }] });

function call(name, a) {
  switch (name) {
    case 'devices': return text(adb(['devices', '-l']));
    case 'launch': {
      if (!/^[A-Za-z0-9_.]+$/.test(a.package)) throw new Error('invalid package name');
      sh('monkey', '-p', a.package, '-c', 'android.intent.category.LAUNCHER', '1');
      return text(`opened ${a.package}`);
    }
    case 'screenshot': {
      const png = cleanPng(adb(['exec-out', 'screencap', '-p'], { binary: true, timeout: 30000 }));
      const dir = path.join(runDir(), 'screenshots', a.phase === 'after' ? 'after' : 'before');
      fs.mkdirSync(dir, { recursive: true });
      const file = path.join(dir, safeName(a.name, 'shot-' + Date.now()) + '.png');
      fs.writeFileSync(file, png);
      const rel = path.relative(runDir(), file).split(path.sep).join('/');
      const content = [{ type: 'text', text: `saved ${rel}` }];
      if (a.return_image !== false) content.push({ type: 'image', data: Buffer.from(png).toString('base64'), mimeType: 'image/png' });
      return { content };
    }
    case 'screen_text': {
      try { return text(visibleList(dumpNodes())); } catch (e) { if (e instanceof NotIdle) return { ...text(NOT_IDLE_MESSAGE), isError: true }; throw e; }
    }
    case 'tap': sh('input', 'tap', String(Math.round(a.x)), String(Math.round(a.y))); return text(`tapped (${Math.round(a.x)},${Math.round(a.y)})`);
    case 'tap_text': {
      const q = a.text.toLowerCase();
      let nodes;
      try { nodes = dumpNodes(); } catch (e) { if (e instanceof NotIdle) return { ...text(NOT_IDLE_MESSAGE + ' Tap by coordinates from the screenshot.'), isError: true }; throw e; }
      const hits = nodes.filter((n) => (n.text + ' ' + n.desc).toLowerCase().includes(q) && n.x2 > n.x1);
      const n = hits[a.index || 0];
      if (!n) return { ...text(`nothing visible matches "${a.text}"`), isError: true };
      sh('input', 'tap', String(n.cx), String(n.cy));
      return text(`tapped "${n.text || n.desc}" at (${n.cx},${n.cy})${hits.length > 1 ? ` (${hits.length} matches)` : ''}`);
    }
    case 'long_press': sh('input', 'swipe', ...[a.x, a.y, a.x, a.y].map((v) => String(Math.round(v))), String(a.ms || 800)); return text('long-pressed');
    case 'swipe': sh('input', 'swipe', ...[a.x1, a.y1, a.x2, a.y2].map((v) => String(Math.round(v))), String(a.ms || 300)); return text('swiped');
    case 'type_text': {
      if (/[^\x20-\x7e]/.test(a.text)) return { ...text('adb input can only type ASCII; record this as a test limitation'), isError: true };
      sh('input', 'text', a.text.replace(/ /g, '%s').replace(/([\\'"`$&|;<>()])/g, '\\$1'));
      return text('typed');
    }
    case 'press': sh('input', 'keyevent', KEYS[a.key]); return text(`pressed ${a.key}`);
    case 'wait': {
      const ms = Math.min(15, Math.max(0, Number(a.seconds ?? 2))) * 1000;
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
      return text(`waited ${ms / 1000}s`);
    }
    default: throw new Error(`unknown tool ${name}`);
  }
}

// --- MCP stdio (newline-delimited JSON-RPC 2.0) ---
function send(msg) { process.stdout.write(JSON.stringify(msg) + '\n'); }
function handle(req) {
  const { id, method, params } = req;
  if (method === 'initialize') {
    return send({ jsonrpc: '2.0', id, result: { protocolVersion: params?.protocolVersion || '2025-06-18', capabilities: { tools: {} }, serverInfo: { name: 'pxd-android', version: '3.1.0' } } });
  }
  if (method && method.startsWith('notifications/')) return;
  if (method === 'ping') return send({ jsonrpc: '2.0', id, result: {} });
  if (method === 'tools/list') return send({ jsonrpc: '2.0', id, result: { tools: TOOLS } });
  if (method === 'tools/call') {
    try {
      return send({ jsonrpc: '2.0', id, result: call(params.name, params.arguments || {}) });
    } catch (e) {
      return send({ jsonrpc: '2.0', id, result: { content: [{ type: 'text', text: 'error: ' + (e.stderr ? String(e.stderr) : e.message) }], isError: true } });
    }
  }
  if (id !== undefined) send({ jsonrpc: '2.0', id, error: { code: -32601, message: `method not found: ${method}` } });
}

if (require.main === module) {
  let buf = '';
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', (chunk) => {
    buf += chunk;
    let i;
    while ((i = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, i).trim();
      buf = buf.slice(i + 1);
      if (!line) continue;
      try { handle(JSON.parse(line)); } catch (e) { send({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'parse error' } }); }
    }
  });
}

module.exports = { TOOLS, visibleList, safeName, handle, cleanPng, dumpSucceeded, parseNodes };
