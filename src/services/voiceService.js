/**
 * TOPDOO NEURAL VOICE STUDIO SERVICE
 * Hệ thống âm thanh độc quyền Topdoo
 * Hỗ trợ Zero-shot Voice Cloning, Multi-Engine TTS (Topdoo Neural Core, Studio Master, Natural Dialogue)
 */

const VOICEBOX_STORAGE_KEY = 'topdoo_voicebox_config';
const VOICE_PROFILES_KEY = 'topdoo_voice_profiles';

export const DEFAULT_VOICE_PROFILES = [
  {
    id: 'kokoro-vi-huyen',
    name: 'Huyền Trang',
    gender: 'Nữ',
    language: 'vi-VN',
    description: 'Giọng Nữ Tiếng Việt truyền cảm, phát âm tròn vành, tự nhiên',
    engine: 'Topdoo Neural Core',
    tags: ['Thuyết minh', 'Quảng cáo', 'Tin tức'],
    sampleRate: '24kHz',
    isCloned: false,
    tone: 'Nữ cao trong trẻo (Soprano)',
    pitchMultiplier: 1.05,
    rateMultiplier: 1.02,
    sampleText: 'Chào mừng bạn đến với Topdoo Studio! Hệ thống đã sẵn sàng hỗ trợ bạn sáng tạo nội dung đỉnh cao.',
    avatar: 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=120&q=80'
  },
  {
    id: 'kokoro-vi-minh',
    name: 'Minh Quân',
    gender: 'Nam',
    language: 'vi-VN',
    description: 'Giọng Nam Tiếng Việt trầm ấm, chững chạc, phong thái bản tin SecOps',
    engine: 'Topdoo Neural Core',
    tags: ['Bản tin', 'Cảnh báo an ninh', 'Tutorial'],
    sampleRate: '24kHz',
    isCloned: false,
    tone: 'Nam trung trầm ấm (Baritone)',
    pitchMultiplier: 0.83,
    rateMultiplier: 0.98,
    sampleText: 'Bản tin an ninh Topdoo: Hệ thống vừa phát hiện và ngăn chặn thành công các chiến dịch lừa đảo mạo danh ngân hàng.',
    avatar: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=120&q=80'
  },
  {
    id: 'qwen-narrator',
    name: 'Hoàng Nam',
    gender: 'Nam',
    language: 'vi-VN',
    description: 'Giọng Thuyết Minh Điện Ảnh, giàu cảm xúc, nhấn nhá kịch tính',
    engine: 'Topdoo Studio Master',
    tags: ['Điện ảnh', 'Kể chuyện', 'Audiobook'],
    sampleRate: '44.1kHz',
    isCloned: false,
    tone: 'Nam siêu trầm điện ảnh (Deep Bass)',
    pitchMultiplier: 0.71,
    rateMultiplier: 0.89,
    sampleText: 'Trong kỷ nguyên số đầy thách thức, chỉ có sự cảnh giác và công nghệ bảo vệ tối tân mới bảo đảm an toàn cho bạn.',
    avatar: 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=120&q=80'
  },
  {
    id: 'topdoo-vi-giabao',
    name: 'Gia Bảo',
    gender: 'Nam',
    language: 'vi-VN',
    description: 'Giọng Nam trẻ trung, năng động, phù hợp review công nghệ & TikTok/Reels',
    engine: 'Topdoo Neural Core',
    tags: ['Review', 'Vlog', 'Năng động'],
    sampleRate: '44.1kHz',
    isCloned: false,
    tone: 'Nam trẻ trung năng động (Tenor)',
    pitchMultiplier: 0.94,
    rateMultiplier: 1.06,
    sampleText: 'Xin chào anh em! Hôm nay mình sẽ cùng trải nghiệm bộ công cụ AI cực chất vừa ra mắt trên nền tảng Topdoo.',
    avatar: 'https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?auto=format&fit=crop&w=120&q=80'
  },
  {
    id: 'chatter-podcaster',
    name: 'Thu Hà',
    gender: 'Nữ',
    language: 'vi-VN',
    description: 'Giọng Podcast đối thoại thân mật, trò chuyện đời thường',
    engine: 'Topdoo Natural Dialogue',
    tags: ['Podcast', 'Phỏng vấn', 'Radio'],
    sampleRate: '32kHz',
    isCloned: false,
    tone: 'Nữ trung ấm áp (Mezzo-Soprano)',
    pitchMultiplier: 0.87,
    rateMultiplier: 0.95,
    sampleText: 'Chào các bạn, hôm nay chúng ta cùng ngồi lại để chia sẻ những bí quyết bảo vệ quyền riêng tư số nhé.',
    avatar: 'https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=120&q=80'
  },
  {
    id: 'kokoro-en-sarah',
    name: 'Sarah Jenkins',
    gender: 'Nữ',
    language: 'en-US',
    description: 'Giọng Nữ Bản Xứ Mỹ thanh lịch, chuẩn quốc tế cho video toàn cầu',
    engine: 'Topdoo Neural Core',
    tags: ['English US', 'Global Pitch', 'Tech'],
    sampleRate: '24kHz',
    isCloned: false,
    tone: 'Bản xứ Mỹ (US Native Elegance)',
    pitchMultiplier: 1.00,
    rateMultiplier: 1.00,
    sampleText: 'Welcome to Topdoo Studio. Experience next-generation AI speech synthesis with studio-grade fidelity and natural emotion.',
    avatar: 'https://images.unsplash.com/photo-1544005313-94ddf0286df2?auto=format&fit=crop&w=120&q=80'
  }
];

export function getVoiceboxConfig() {
  const fallback = {
    baseUrl: '/api/voicebox',
    apiKey: '',
    enabled: true,
    timeoutMs: 30000
  };
  if (typeof window === 'undefined') return fallback;
  try {
    const raw = localStorage.getItem(VOICEBOX_STORAGE_KEY);
    return raw ? { ...fallback, ...JSON.parse(raw) } : fallback;
  } catch (_) {
    return fallback;
  }
}

export function saveVoiceboxConfig(cfg) {
  if (typeof window === 'undefined') return;
  try {
    localStorage.setItem(VOICEBOX_STORAGE_KEY, JSON.stringify(cfg));
  } catch (_) {}
}

/**
 * Lấy danh sách Voice Profiles (Gồm Preset + Giọng do User tự Clone)
 * Tự động đồng bộ các thông số âm học mới nhất (pitchMultiplier, tone, sampleText)
 */
export function getVoiceProfiles() {
  if (typeof window === 'undefined') return DEFAULT_VOICE_PROFILES;
  try {
    const raw = localStorage.getItem(VOICE_PROFILES_KEY);
    if (!raw) {
      localStorage.setItem(VOICE_PROFILES_KEY, JSON.stringify(DEFAULT_VOICE_PROFILES));
      return DEFAULT_VOICE_PROFILES;
    }
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed) || parsed.length === 0) return DEFAULT_VOICE_PROFILES;

    const customCloned = parsed.filter(p => p.isCloned);
    const updatedPresets = DEFAULT_VOICE_PROFILES.map(def => {
      const existing = parsed.find(p => p.id === def.id);
      return existing
        ? {
            ...existing,
            pitchMultiplier: def.pitchMultiplier,
            rateMultiplier: def.rateMultiplier,
            tone: def.tone,
            sampleText: def.sampleText,
            engine: def.engine
          }
        : def;
    });

    const combined = [...customCloned, ...updatedPresets];
    localStorage.setItem(VOICE_PROFILES_KEY, JSON.stringify(combined));
    return combined;
  } catch (_) {
    return DEFAULT_VOICE_PROFILES;
  }
}

/**
 * Xóa một giọng đọc nhân bản khỏi LocalStorage & máy chủ Topdoo Voice
 */
export async function deleteVoiceProfile(profileId) {
  if (!profileId) return getVoiceProfiles();
  try {
    await fetch(`/api/voice/profiles/${encodeURIComponent(profileId)}`, {
      method: 'DELETE'
    }).catch(() => {});
  } catch (_) {}

  const current = getVoiceProfiles();
  const filtered = current.filter(p => p.id !== profileId);
  try {
    localStorage.setItem(VOICE_PROFILES_KEY, JSON.stringify(filtered));
  } catch (_) {}
  return filtered;
}

/**
 * Kiểm tra kết nối tới Topdoo Neural Voice Engine (/api/voice/health)
 */
export async function checkVoiceboxHealth() {
  const cfg = getVoiceboxConfig();
  const startTime = Date.now();
  const endpoints = ['/api/voice/health', `${cfg.baseUrl}/health`];

  for (const url of endpoints) {
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 2500);

      const response = await fetch(url, {
        method: 'GET',
        signal: controller.signal
      });
      clearTimeout(timeoutId);

      const latencyMs = Date.now() - startTime;
      if (response.ok) {
        const data = await response.json().catch(() => ({}));
        return {
          isOnline: true,
          latencyMs,
          engine: data.engine || 'Topdoo Neural Voice Engine',
          activeProfiles: data.profiles_count || getVoiceProfiles().length,
          omnivoiceReady: Boolean(data.omnivoice_ready),
          version: data.version || '2.0.0'
        };
      }
    } catch (_) {}
  }

  return {
    isOnline: false,
    latencyMs: Date.now() - startTime,
    fallbackMode: 'Web Speech Engine'
  };
}

/**
 * Phát Audio Blob và trả về kết quả chuẩn hóa cho Studio UI
 */
async function buildPlayedAudioResult({ audioBlob, contentType, headers, selectedProfile, text, speed, startTime, routedVia }) {
  const audioUrl = URL.createObjectURL(audioBlob);
  const headerVoice = headers.get('X-Topdoo-Voice-Used') || '';
  const headerEngine = headers.get('X-Topdoo-Engine') || selectedProfile.engine;
  const format = contentType.includes('wav') ? 'wav' : 'mp3';

  let audioElement = null;
  if (typeof window !== 'undefined') {
    audioElement = new Audio(audioUrl);
    window.__topdooCurrentAudio = audioElement;
    await audioElement.play().catch(() => {});
  }

  return {
    success: true,
    audioUrl,
    audioElement,
    format,
    durationSec: Math.max(2, Math.round(text.length / (14 * (Number(speed) || 1.0)))),
    engine: headerEngine,
    voiceUsed: headerVoice,
    routedVia,
    latencyMs: Date.now() - startTime,
    profile: selectedProfile
  };
}

/**
 * Tổng hợp bất đồng bộ qua OmniVoice-GGUF (tránh timeout proxy khi chạy CPU)
 */
async function synthesizeViaOmniVoiceAsync({ text, selectedProfile, speed, pitch, onProgress, startTime }) {
  const controller = new AbortController();
  if (typeof window !== 'undefined') {
    window.__topdooSynthesizeAbort = controller;
  }

  const startRes = await fetch('/api/voice/synthesize-async', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text,
      profileId: selectedProfile.id,
      speed: Number(speed) || 1.0,
      pitch: Number(pitch) || 1.0,
      gender: selectedProfile.gender,
      acousticProfile: selectedProfile.isCloned ? selectedProfile : undefined,
      useOmniVoice: true
    }),
    signal: controller.signal
  });

  if (!startRes.ok) {
    const errData = await startRes.json().catch(() => ({}));
    throw new Error(errData?.detail || `HTTP ${startRes.status}`);
  }

  const { jobId } = await startRes.json();
  if (typeof window !== 'undefined') {
    window.__topdooActiveJobId = jobId;
  }
  onProgress?.({ progress: 4, detail: 'Đã đưa vào hàng đợi OmniVoice Neural...', status: 'queued' });

  const deadline = Date.now() + 360000;
  while (Date.now() < deadline) {
    if (controller.signal.aborted) {
      throw new DOMException('Aborted', 'AbortError');
    }
    await new Promise((resolve, reject) => {
      const t = setTimeout(resolve, 1200);
      controller.signal.addEventListener('abort', () => {
        clearTimeout(t);
        reject(new DOMException('Aborted', 'AbortError'));
      }, { once: true });
    });

    const jobRes = await fetch(`/api/voice/jobs/${encodeURIComponent(jobId)}`, {
      signal: controller.signal
    });
    if (!jobRes.ok) {
      throw new Error(`Không thể đọc trạng thái tác vụ (${jobRes.status})`);
    }
    const job = await jobRes.json();
    onProgress?.({
      progress: Number(job.progress) || 0,
      detail: job.detail || 'Đang tổng hợp OmniVoice Neural...',
      status: job.status
    });

    if (job.status === 'done') {
      const audioRes = await fetch(`/api/voice/jobs/${encodeURIComponent(jobId)}/audio`, {
        signal: controller.signal
      });
      if (!audioRes.ok) {
        throw new Error(`Lỗi tải file âm thanh (${audioRes.status})`);
      }
      if (typeof window !== 'undefined') {
        if (window.__topdooActiveJobId === jobId) window.__topdooActiveJobId = null;
        if (window.__topdooSynthesizeAbort === controller) window.__topdooSynthesizeAbort = null;
      }
      const audioBlob = await audioRes.blob();
      return buildPlayedAudioResult({
        audioBlob,
        contentType: audioRes.headers.get('content-type') || 'audio/mpeg',
        headers: audioRes.headers,
        selectedProfile,
        text,
        speed,
        startTime,
        routedVia: 'OmniVoice GGUF Neural Studio'
      });
    }

    if (job.status === 'error') {
      throw new Error(job.error || 'OmniVoice synthesis failed');
    }
    if (job.status === 'cancelled') {
      throw new DOMException('Cancelled', 'AbortError');
    }
  }

  throw new Error('Quá thời gian xử lý OmniVoice CPU.');
}

/**
 * Sinh giọng nói từ văn bản (Text to Speech)
 * - Giọng Clone có RVQ hoặc chế độ OmniVoice HD -> /api/voice/synthesize-async
 * - Giọng Preset nhanh -> /api/voice/synthesize (< 1s)
 */
export async function synthesizeSpeech({
  text,
  profileId = 'kokoro-vi-huyen',
  speed = 1.0,
  pitch = 1.0,
  useOmniVoice = false,
  onProgress = null
}) {
  const profiles = getVoiceProfiles();
  const selectedProfile = profiles.find(p => p.id === profileId) || profiles[0];
  const startTime = Date.now();
  const shouldUseOmniVoice = Boolean(useOmniVoice || selectedProfile?.hasOmniVoice);

  stopAllSpeech();

  let wasAbortedByUser = false;
  let serverErrorDetail = '';
  try {
    if (shouldUseOmniVoice) {
      try {
        return await synthesizeViaOmniVoiceAsync({
          text,
          selectedProfile,
          speed,
          pitch,
          onProgress,
          startTime
        });
      } catch (omniErr) {
        if (omniErr?.name === 'AbortError' || omniErr === 'user_cancelled') {
          throw omniErr;
        }
        // Fallback sang Fast Neural nếu OmniVoice chưa sẵn sàng trên server
        console.warn('OmniVoice fallback sang Fast Neural:', omniErr?.message || omniErr);
      }
    }

    const controller = new AbortController();
    if (typeof window !== 'undefined') {
      window.__topdooSynthesizeAbort = controller;
    }
    const timeoutId = setTimeout(() => {
      try { controller.abort('timeout'); } catch (_) {}
    }, 30000);

    const response = await fetch('/api/voice/synthesize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text,
        profileId: selectedProfile.id,
        speed: Number(speed) || 1.0,
        pitch: Number(pitch) || 1.0,
        gender: selectedProfile.gender,
        acousticProfile: selectedProfile.isCloned ? selectedProfile : undefined
      }),
      signal: controller.signal
    });
    clearTimeout(timeoutId);
    if (typeof window !== 'undefined' && window.__topdooSynthesizeAbort === controller) {
      window.__topdooSynthesizeAbort = null;
    }

    if (response.ok) {
      const contentType = response.headers.get('content-type') || '';
      if (contentType.includes('audio')) {
        const audioBlob = await response.blob();
        return buildPlayedAudioResult({
          audioBlob,
          contentType,
          headers: response.headers,
          selectedProfile,
          text,
          speed,
          startTime,
          routedVia: 'Topdoo Neural Voice Engine (Fast Studio)'
        });
      }
    } else {
      const errData = await response.json().catch(() => ({}));
      serverErrorDetail = errData?.detail || '';
    }
  } catch (err) {
    if (err?.name === 'AbortError' || err === 'user_cancelled') {
      wasAbortedByUser = (typeof window !== 'undefined' && window.__topdooUserAbortedSynth === true);
      if (typeof window !== 'undefined') window.__topdooUserAbortedSynth = false;
    }
    serverErrorDetail = serverErrorDetail || err?.message || '';
    console.warn('Topdoo Neural Voice server fallback:', serverErrorDetail);
  }

  if (wasAbortedByUser) {
    return {
      success: false,
      aborted: true,
      error: 'Đã dừng tạo âm thanh theo yêu cầu.'
    };
  }

  return {
    success: false,
    error: serverErrorDetail || 'Máy chủ giọng nói Topdoo AI đang bận hoặc kết nối bị gián đoạn. Vui lòng thử bấm Phát lại.'
  };
}

/**
 * Nhân bản giọng mới (Zero-shot Neural Voice Cloning + Acoustic DNA)
 * Gửi file/bản ghi âm mẫu + văn bản tham chiếu lên /api/voice/clone để mã hóa RVQ & F0.
 */
export async function cloneVoiceProfile({
  voiceName,
  sampleAudioBlobOrFile,
  description,
  gender = 'auto',
  refText = ''
}) {
  const startTime = Date.now();

  if (!sampleAudioBlobOrFile) {
    return {
      success: false,
      error: 'Vui lòng ghi âm hoặc chọn file âm thanh mẫu (3 - 15 giây) trước khi bắt đầu nhân bản.'
    };
  }

  const formData = new FormData();
  const fileName = sampleAudioBlobOrFile.name || 'voice_sample.webm';
  formData.append('audio', sampleAudioBlobOrFile, fileName);
  formData.append('name', (voiceName || '').trim() || 'Giọng nhân bản mới');
  formData.append('gender', gender || 'auto');
  formData.append('description', (description || '').trim());
  formData.append('refText', (refText || '').trim());

  let serverProfile = null;
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 60000);

    const res = await fetch('/api/voice/clone', {
      method: 'POST',
      body: formData,
      signal: controller.signal
    });
    clearTimeout(timeoutId);

    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data?.profile) {
      return {
        success: false,
        error: data?.detail || data?.error || `Máy chủ không thể phân tích mẫu giọng nói (HTTP ${res.status}).`
      };
    }
    serverProfile = data.profile;
  } catch (err) {
    return {
      success: false,
      error: err?.name === 'AbortError'
        ? 'Quá thời gian xử lý file âm thanh. Vui lòng thử đoạn mẫu ngắn hơn (3 - 10 giây).'
        : 'Không thể kết nối tới Topdoo Voice Cloning Server để trích xuất giọng nói.'
    };
  }

  const newProfile = {
    ...serverProfile,
    createdAt: new Date().toISOString()
  };

  const current = getVoiceProfiles();
  const updated = [newProfile, ...current];
  try {
    localStorage.setItem(VOICE_PROFILES_KEY, JSON.stringify(updated));
  } catch (_) {}

  return {
    success: true,
    profile: newProfile,
    latencyMs: Date.now() - startTime
  };
}

/**
 * Dừng mọi âm thanh đang phát (cả Audio element lẫn Web Speech)
 */
export function stopAllSpeech(isUserAction = false) {
  if (typeof window !== 'undefined') {
    if (window.__topdooActiveJobId) {
      const activeId = window.__topdooActiveJobId;
      window.__topdooActiveJobId = null;
      if (isUserAction) {
        fetch(`/api/voice/jobs/${encodeURIComponent(activeId)}`, { method: 'DELETE' }).catch(() => {});
      }
    }
    if (window.__topdooSynthesizeAbort) {
      try {
        window.__topdooUserAbortedSynth = isUserAction;
        window.__topdooSynthesizeAbort.abort('user_cancelled');
      } catch (_) {}
      window.__topdooSynthesizeAbort = null;
    }
    if (window.__topdooCurrentAudio) {
      try {
        window.__topdooCurrentAudio.pause();
        window.__topdooCurrentAudio.currentTime = 0;
      } catch (_) {}
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  }
}

