// frontend/js/tinyasr-client.js
// Optional On-Device Speech-to-Text (TinyASR WASM) for Saral-Niti.
// - Zero model files bundled in Git/Vercel: packs load on demand from Hugging Face CDN.
// - Single-threaded WASM (no SharedArrayBuffer / COOP-COEP headers required).
// - Caches downloaded packs in Cache API ('saral-tinyasr-v1') so users download once.
// - Falls back transparently to Groq Whisper (/api/voice/transcribe) if not downloaded or on any error.

(function () {
  const CACHE_NAME = 'saral-tinyasr-v1';
  const HF_MODELS = 'https://huggingface.co/TelegramMessenger/TinyASR/resolve/main/models/';
  const WASM_URLS = [
    'https://dkaraush.github.io/tinyasr/web/tinyasr.wasm',
    'https://cdn.jsdelivr.net/gh/dkaraush/tinyasr@main/web/tinyasr.wasm',
  ];

  // Maps Saral-Niti reply language selector values -> TinyASR pack + language code
  const PACKS = {
    hi: { file: 'hi-mr-ur.tzf.gz', label: 'Hindi / Hinglish / Marathi', mb: 31.8, lang: 'hi' },
    en: { file: 'en-ru-uk.tzf.gz', label: 'English', mb: 33.4, lang: 'en' },
    indic_east: { file: 'gu-bn-pa-si-or-as.tzf.gz', label: 'Bengali / Gujarati / Punjabi', mb: 36.5, lang: 'bn' },
    indic_south: { file: 'ta-te-kn-ml.tzf.gz', label: 'Tamil / Telugu / Kannada / Malayalam', mb: 37.0, lang: 'ta' },
  };

  const LANG_MAP = {
    auto: { pack: 'hi', lang: 'hi' },
    Hindi: { pack: 'hi', lang: 'hi' },
    Hinglish: { pack: 'hi', lang: 'hi' },
    Marathi: { pack: 'hi', lang: 'mr' },
    Urdu: { pack: 'hi', lang: 'ur' },
    English: { pack: 'en', lang: 'en' },
    Bengali: { pack: 'indic_east', lang: 'bn' },
    Gujarati: { pack: 'indic_east', lang: 'gu' },
    Punjabi: { pack: 'indic_east', lang: 'pa' },
    Tamil: { pack: 'indic_south', lang: 'ta' },
    Telugu: { pack: 'indic_south', lang: 'te' },
    Kannada: { pack: 'indic_south', lang: 'kn' },
    Malayalam: { pack: 'indic_south', lang: 'ml' },
  };

  let wasmExports = null;
  let wasmMemory = null;
  let vadBytes = null;
  const loadedModels = new Map(); // packFile -> modelPtr

  function isSupported() {
    return (
      typeof WebAssembly !== 'undefined' &&
      typeof DecompressionStream !== 'undefined' &&
      typeof caches !== 'undefined' &&
      typeof AudioContext !== 'undefined'
    );
  }

  function resolveLang(selectedLang) {
    return LANG_MAP[selectedLang] || LANG_MAP.auto;
  }

  function getPackInfo(selectedLang) {
    const { pack, lang } = resolveLang(selectedLang);
    return { ...PACKS[pack], packKey: pack, langCode: lang };
  }

  async function isPackCached(selectedLang) {
    if (!isSupported()) return false;
    try {
      const info = getPackInfo(selectedLang);
      const cache = await caches.open(CACHE_NAME);
      const match = await cache.match(HF_MODELS + info.file);
      return Boolean(match);
    } catch {
      return false;
    }
  }

  async function fetchAndDecompressGz(url, onProgress) {
    const cache = await caches.open(CACHE_NAME);
    const cached = await cache.match(url);
    if (cached) {
      if (onProgress) onProgress(100);
      return new Uint8Array(await cached.arrayBuffer());
    }

    const res = await fetch(url, { mode: 'cors' });
    if (!res.ok) throw new Error(`Download failed (${res.status}) for ${url}`);

    const total = Number(res.headers.get('Content-Length') || 0);
    let bytes;
    if (res.body && total > 0 && onProgress) {
      const reader = res.body.getReader();
      const chunks = [];
      let received = 0;
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
        received += value.length;
        onProgress(Math.min(99, Math.round((received / total) * 100)));
      }
      const merged = new Uint8Array(received);
      let off = 0;
      for (const c of chunks) {
        merged.set(c, off);
        off += c.length;
      }
      bytes = merged;
    } else {
      bytes = new Uint8Array(await res.arrayBuffer());
    }

    const ds = new DecompressionStream('gzip');
    const decompressedStream = new Blob([bytes]).stream().pipeThrough(ds);
    const decompressed = new Uint8Array(await new Response(decompressedStream).arrayBuffer());

    // Store already-decompressed bytes so future loads are instant
    try {
      await cache.put(
        url,
        new Response(decompressed, { headers: { 'Content-Type': 'application/octet-stream' } })
      );
    } catch {
      // ignore quota errors
    }
    if (onProgress) onProgress(100);
    return decompressed;
  }

  async function ensureWasmReady() {
    if (wasmExports) return;
    let lastErr = null;
    for (const url of WASM_URLS) {
      try {
        const res = await fetch(url, { mode: 'cors' });
        if (!res.ok) throw new Error(`WASM HTTP ${res.status}`);
        const bytes = await res.arrayBuffer();
        const mod = await WebAssembly.instantiate(bytes, {
          env: {
            tinyasr_web_parallel_for: () => 0,
          },
        });
        wasmExports = mod.instance.exports;
        wasmMemory = wasmExports.memory;
        return;
      } catch (err) {
        lastErr = err;
      }
    }
    throw lastErr || new Error('Failed to initialize TinyASR WASM');
  }

  function readCStr(ptr) {
    if (!ptr) return '';
    const u8 = new Uint8Array(wasmMemory.buffer);
    let end = ptr;
    while (end < u8.length && u8[end] !== 0) end++;
    return new TextDecoder().decode(u8.subarray(ptr, end));
  }

  function writeBytes(arr) {
    const ptr = wasmExports.tinyasr_alloc(arr.length);
    new Uint8Array(wasmMemory.buffer, ptr, arr.length).set(arr);
    return [ptr, arr.length];
  }

  function writeCStr(str) {
    const enc = new TextEncoder().encode(str + '\0');
    return writeBytes(enc);
  }

  async function ensurePackLoaded(selectedLang, onProgress) {
    await ensureWasmReady();
    if (!vadBytes) {
      vadBytes = await fetchAndDecompressGz(HF_MODELS + 'silero_vad.onnx.gz');
    }
    const info = getPackInfo(selectedLang);
    if (loadedModels.has(info.file)) {
      return { modelPtr: loadedModels.get(info.file), langCode: info.langCode };
    }
    const modelBytes = await fetchAndDecompressGz(HF_MODELS + info.file, onProgress);
    const mBuf = writeBytes(modelBytes);
    const vBuf = writeBytes(vadBytes);
    const errPtr = wasmExports.tinyasr_alloc(256);
    new Uint8Array(wasmMemory.buffer, errPtr, 256).fill(0);
    const modelPtr = wasmExports.tinyasr_load(mBuf[0], mBuf[1], vBuf[0], vBuf[1], errPtr, 256);
    wasmExports.tinyasr_dealloc(mBuf[0], mBuf[1]);
    wasmExports.tinyasr_dealloc(vBuf[0], vBuf[1]);
    const errMsg = readCStr(errPtr);
    wasmExports.tinyasr_dealloc(errPtr, 256);
    if (!modelPtr) throw new Error(errMsg || `Could not load ${info.file}`);
    loadedModels.set(info.file, modelPtr);
    return { modelPtr, langCode: info.langCode };
  }

  async function downloadPack(selectedLang, onProgress) {
    if (!isSupported()) throw new Error('Browser does not support on-device WebAssembly ASR');
    await ensurePackLoaded(selectedLang, onProgress);
    return true;
  }

  async function blobToPcm16k(blob) {
    const arr = await blob.arrayBuffer();
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const decoded = await audioCtx.decodeAudioData(arr);
    await audioCtx.close().catch(() => {});

    const targetRate = 16000;
    const frameCount = Math.ceil(decoded.duration * targetRate);
    const offline = new OfflineAudioContext(1, Math.max(1, frameCount), targetRate);
    const src = offline.createBufferSource();
    src.buffer = decoded;
    src.connect(offline.destination);
    src.start(0);
    const rendered = await offline.startRendering();
    return rendered.getChannelData(0);
  }

  async function transcribeBlob(audioBlob, selectedLang) {
    const { modelPtr, langCode } = await ensurePackLoaded(selectedLang);
    const pcm = await blobToPcm16k(audioBlob);
    const lBuf = writeCStr(langCode);
    const errPtr = wasmExports.tinyasr_alloc(512);
    new Uint8Array(wasmMemory.buffer, errPtr, 512).fill(0);

    const sessionPtr = wasmExports.tinyasr_session_new(
      modelPtr,
      lBuf[0],
      wasmExports.tinyasr_clock(),
      4,
      0,
      errPtr,
      512
    );
    wasmExports.tinyasr_dealloc(lBuf[0], lBuf[1]);
    const errMsg = readCStr(errPtr);
    wasmExports.tinyasr_dealloc(errPtr, 512);
    if (!sessionPtr) throw new Error(errMsg || 'TinyASR session failed');

    try {
      const byteLen = pcm.length * 4;
      const pPtr = wasmExports.tinyasr_alloc(byteLen);
      new Float32Array(wasmMemory.buffer, pPtr, pcm.length).set(pcm);
      wasmExports.tinyasr_session_push(sessionPtr, pPtr, pcm.length);
      wasmExports.tinyasr_dealloc(pPtr, byteLen);

      const evPtr = wasmExports.tinyasr_session_finish(sessionPtr);
      const rawJson = readCStr(evPtr);
      const events = JSON.parse(rawJson || '[]');
      const text = events
        .map((e) => (e && typeof e.text === 'string' ? e.text.trim() : ''))
        .filter(Boolean)
        .join(' ')
        .trim();
      return text || null;
    } finally {
      wasmExports.tinyasr_session_free(sessionPtr);
    }
  }

  window.SaralTinyASR = {
    isSupported,
    getPackInfo,
    isPackCached,
    downloadPack,
    transcribeBlob,
  };
})();
