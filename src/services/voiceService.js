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
    pitchMultiplier: 1.04,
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
    pitchMultiplier: 0.87,
    rateMultiplier: 0.99,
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
    pitchMultiplier: 0.74,
    rateMultiplier: 0.90,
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
    pitchMultiplier: 1.03,
    rateMultiplier: 1.07,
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
    pitchMultiplier: 0.89,
    rateMultiplier: 0.96,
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
    pitchMultiplier: 1.01,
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
 * Tìm kiếm Voice phù hợp nhất từ danh sách của trình duyệt
 */
function findBestVoiceForProfile(voices, profile) {
  if (!voices || voices.length === 0) return null;

  const targetLang = (profile.language || 'vi').toLowerCase();
  const langPrefix = targetLang.substring(0, 2);

  const langVoices = voices.filter(v => v.lang && v.lang.toLowerCase().includes(langPrefix));

  if (langPrefix === 'en') {
    const priorityEn = ['samantha', 'victoria', 'karen', 'zira', 'google us english', 'natural', 'daniel'];
    for (const name of priorityEn) {
      const match = langVoices.find(v => v.name.toLowerCase().includes(name));
      if (match) return match;
    }
    return langVoices[0] || voices.find(v => v.lang.toLowerCase().includes('en')) || voices[0];
  }

  // Tiếng Việt
  if (langVoices.length > 0) {
    if (profile.gender === 'Nam') {
      const maleVoice = langVoices.find(v => {
        const n = v.name.toLowerCase();
        return n.includes('nam') || n.includes('male') || n.includes('an') || n.includes('quan');
      });
      if (maleVoice) return maleVoice;
    } else {
      const femaleVoice = langVoices.find(v => {
        const n = v.name.toLowerCase();
        return n.includes('linh') || n.includes('mai') || n.includes('female') || n.includes('nu');
      });
      if (femaleVoice) return femaleVoice;
    }
    return langVoices[0];
  }

  return voices[0] || null;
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
 * Sinh giọng nói từ văn bản (Text to Speech)
 * Gọi Topdoo Neural Voice Engine (/api/voice/synthesize) trả về audio MP3 thật
 */
export async function synthesizeSpeech({ text, profileId = 'kokoro-vi-huyen', speed = 1.0, pitch = 1.0 }) {
  const profiles = getVoiceProfiles();
  const selectedProfile = profiles.find(p => p.id === profileId) || profiles[0];
  const startTime = Date.now();

  stopAllSpeech();

  // 1. Gọi Topdoo Neural Voice & Cloning Gateway (/api/voice/synthesize)
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 25000);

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

    if (response.ok) {
      const contentType = response.headers.get('content-type') || '';
      if (contentType.includes('audio')) {
        const audioBlob = await response.blob();
        const audioUrl = URL.createObjectURL(audioBlob);
        const headerVoice = response.headers.get('X-Topdoo-Voice-Used') || '';
        const headerEngine = response.headers.get('X-Topdoo-Engine') || selectedProfile.engine;
        const format = contentType.includes('wav') ? 'wav' : 'mp3';

        if (typeof window !== 'undefined') {
          const audio = new Audio(audioUrl);
          window.__topdooCurrentAudio = audio;
          await audio.play().catch(() => {});
        }

        return {
          success: true,
          audioUrl,
          format,
          durationSec: Math.max(2, Math.round(text.length / (14 * (Number(speed) || 1.0)))),
          engine: headerEngine,
          voiceUsed: headerVoice,
          routedVia: 'Topdoo Neural Voice Engine (Studio HD)',
          latencyMs: Date.now() - startTime,
          profile: selectedProfile
        };
      }
    }
  } catch (err) {
    console.warn('Topdoo Neural Voice server fallback:', err?.message || err);
  }

  // 2. Chế độ Fallback qua Web Speech API (khi máy chủ không phản hồi)
  return new Promise((resolve) => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();

      const proceedUtterance = (voicesList) => {
        const utterance = new SpeechSynthesisUtterance(text);

        const basePitch = selectedProfile.pitchMultiplier !== undefined
          ? selectedProfile.pitchMultiplier
          : (selectedProfile.gender === 'Nam' ? 0.72 : 1.05);

        const baseRate = selectedProfile.rateMultiplier !== undefined
          ? selectedProfile.rateMultiplier
          : 1.0;

        const calculatedPitch = Math.max(0.25, Math.min(2.0, basePitch * Number(pitch)));
        const calculatedRate = Math.max(0.4, Math.min(2.0, baseRate * Number(speed)));

        utterance.pitch = calculatedPitch;
        utterance.rate = calculatedRate;

        const matchedVoice = findBestVoiceForProfile(voicesList, selectedProfile);
        if (matchedVoice) {
          utterance.voice = matchedVoice;
        }

        window.speechSynthesis.speak(utterance);
        const duration = Math.max(2, Math.round(text.length / (14 * calculatedRate)));

        resolve({
          success: true,
          isWebSpeech: true,
          audioUrl: null,
          durationSec: duration,
          engine: selectedProfile.engine,
          routedVia: 'Trình duyệt Web Speech (Dự phòng)',
          pitchApplied: calculatedPitch,
          rateApplied: calculatedRate,
          voiceUsed: matchedVoice ? matchedVoice.name : 'Mặc định',
          latencyMs: Date.now() - startTime,
          profile: selectedProfile
        });
      };

      const voices = window.speechSynthesis.getVoices();
      if (voices && voices.length > 0) {
        proceedUtterance(voices);
      } else {
        window.speechSynthesis.onvoiceschanged = () => {
          proceedUtterance(window.speechSynthesis.getVoices());
        };
        setTimeout(() => {
          proceedUtterance(window.speechSynthesis.getVoices());
        }, 150);
      }
    } else {
      resolve({
        success: false,
        error: 'Trình duyệt không hỗ trợ Web Audio hoặc Voice synthesis.'
      });
    }
  });
}

/**
 * Nhân bản giọng mới (Zero-shot Acoustic Voice Cloning)
 * Bắt buộc gửi file/bản ghi âm mẫu lên /api/voice/clone để trích xuất F0 & phổ âm (LTAS).
 */
export async function cloneVoiceProfile({ voiceName, sampleAudioBlobOrFile, description, gender = 'auto' }) {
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

  let serverProfile = null;
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 30000);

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
export function stopAllSpeech() {
  if (typeof window !== 'undefined') {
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

