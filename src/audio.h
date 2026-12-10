#pragma once
#include <aaudio/AAudio.h>
#include <math.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

typedef enum SndKind {
    SND_BOUNCE = 0,
    SND_SPRING,
    SND_GEM,
    SND_CRUMBLE,
    SND_STREAK,
    SND_DIE,
    SND_CLICK,
    SND_WRAP,
    SND_BONK,
    SND_NEWBEST,
    SND_ANGRY,
    SND_SHIELD,
    SND_SHIELD_SAVE,
    SND_LIFE_LOST,
    SND_LIFE_UP,
    SND_WIND,
} SndKind;

typedef struct SndVoice {
    bool     active;
    SndKind  kind;
    float    t;
    float    dur;
    float    freq;
    float    phase;
    float    phase2;
    float    phase3;
    float    gain;
} SndVoice;

#define SND_VOICES 12
#define SND_QUEUE_CAP 32

typedef struct SndCmd {
    SndKind kind;
    float   param;
} SndCmd;

typedef struct AudioSys {
    AAudioStream      *stream;
    int32_t            sample_rate;
    atomic_bool        muted;
    atomic_uint        q_head;
    atomic_uint        q_tail;
    SndCmd             queue[SND_QUEUE_CAP];
    SndVoice           voices[SND_VOICES];
    uint32_t           rng;
} AudioSys;

static inline float snd_noise(uint32_t *s) {
    uint32_t x = *s;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *s = x;
    return (float)(int32_t)x * (1.0f / 2147483648.0f);
}

static aaudio_data_callback_result_t audio_cb(AAudioStream *stream, void *user,
                                              void *audio_data, int32_t num_frames) {
    (void)stream;
    AudioSys *a = (AudioSys *)user;
    float *out = (float *)audio_data;
    float dt = 1.0f / (float)(a->sample_rate > 0 ? a->sample_rate : 48000);

    // Drain SPSC command queue
    uint32_t tail = atomic_load_explicit(&a->q_tail, memory_order_relaxed);
    uint32_t head = atomic_load_explicit(&a->q_head, memory_order_acquire);
    while (tail != head) {
        SndCmd cmd = a->queue[tail & (SND_QUEUE_CAP - 1u)];
        tail++;
        for (int i = 0; i < SND_VOICES; i++) {
            if (!a->voices[i].active) {
                SndVoice *v = &a->voices[i];
                memset(v, 0, sizeof *v);
                v->active = true;
                v->kind = cmd.kind;
                switch (cmd.kind) {
                case SND_BOUNCE:
                    v->dur = 0.13f;
                    v->freq = cmd.param > 1.0f ? cmd.param : 260.0f;
                    v->gain = 0.22f;
                    break;
                case SND_SPRING:
                    v->dur = 0.34f;
                    v->freq = 240.0f;
                    v->gain = 0.26f;
                    break;
                case SND_GEM:
                    v->dur = 0.28f;
                    v->freq = 880.0f;
                    v->gain = 0.20f;
                    break;
                case SND_CRUMBLE:
                    v->dur = 0.18f;
                    v->freq = 135.0f;
                    v->gain = 0.24f;
                    break;
                case SND_STREAK:
                    v->dur = 0.48f;
                    v->freq = 523.25f * (cmd.param > 0.5f ? cmd.param : 1.0f);
                    v->gain = 0.24f;
                    break;
                case SND_DIE:
                    v->dur = 0.48f;
                    v->freq = 330.0f;
                    v->gain = 0.24f;
                    break;
                case SND_CLICK:
                    v->dur = 0.035f;
                    v->freq = 640.0f;
                    v->gain = 0.14f;
                    break;
                case SND_WRAP:
                    v->dur = 0.14f;
                    v->freq = 320.0f;
                    v->gain = 0.13f;
                    break;
                case SND_BONK:
                    v->dur = 0.065f;
                    v->freq = 210.0f;
                    v->gain = 0.16f;
                    break;
                case SND_NEWBEST:
                    v->dur = 0.62f;
                    v->freq = 523.25f;
                    v->gain = 0.26f;
                    break;
                case SND_ANGRY:
                    v->dur = 0.52f;
                    v->freq = 196.0f;
                    v->gain = 0.26f;
                    break;
                case SND_SHIELD:
                    v->dur = 0.38f;
                    v->freq = 587.3f;
                    v->gain = 0.21f;
                    break;
                case SND_SHIELD_SAVE:
                    v->dur = 0.34f;
                    v->freq = 330.0f;
                    v->gain = 0.24f;
                    break;
                case SND_LIFE_LOST:
                    v->dur = 0.38f;
                    v->freq = 440.0f;
                    v->gain = 0.25f;
                    break;
                case SND_LIFE_UP:
                    v->dur = 0.42f;
                    v->freq = 440.0f;
                    v->gain = 0.24f;
                    break;
                case SND_WIND:
                    v->dur = 0.30f;
                    v->freq = 300.0f + 500.0f * (cmd.param > 0.0f ? cmd.param : 0.0f);
                    v->gain = 0.10f + 0.14f * (cmd.param > 0.0f ? cmd.param : 0.0f);
                    break;
                }
                break;
            }
        }
    }
    atomic_store_explicit(&a->q_tail, tail, memory_order_release);

    bool muted = atomic_load_explicit(&a->muted, memory_order_relaxed);
    if (muted) {
        memset(out, 0, (size_t)num_frames * sizeof(float));
        return AAUDIO_CALLBACK_RESULT_CONTINUE;
    }

    for (int32_t f = 0; f < num_frames; f++) {
        float mix = 0.0f;
        for (int i = 0; i < SND_VOICES; i++) {
            SndVoice *v = &a->voices[i];
            if (!v->active) continue;
            float u = v->t / v->dur;
            if (u >= 1.0f) { v->active = false; continue; }

            float s = 0.0f;
            const float tau = 6.28318530718f;
            switch (v->kind) {
            case SND_BOUNCE: {
                float env = (1.0f - u) * (1.0f - u);
                float f_inst = v->freq * (1.0f + 0.45f * expf(-u * 14.0f));
                v->phase += tau * f_inst * dt;
                s = sinf(v->phase) * env;
                break;
            }
            case SND_SPRING: {
                float env = sinf(u * 3.14159265f) * (1.0f - 0.5f * u);
                float wob = 1.0f + 0.12f * sinf(u * 42.0f);
                float f_inst = v->freq * (0.9f + 1.8f * u) * wob;
                v->phase += tau * f_inst * dt;
                v->phase2 += tau * (f_inst * 2.0f) * dt;
                s = (0.72f * sinf(v->phase) + 0.28f * sinf(v->phase2)) * env;
                break;
            }
            case SND_GEM: {
                float env = expf(-u * 6.5f);
                float f_inst = (u < 0.28f) ? v->freq : (v->freq * 1.498f); // fifth jump
                v->phase += tau * f_inst * dt;
                v->phase2 += tau * (f_inst * 2.0f) * dt;
                s = (0.75f * sinf(v->phase) + 0.25f * sinf(v->phase2)) * env;
                break;
            }
            case SND_CRUMBLE: {
                float env = expf(-u * 9.0f);
                v->phase += tau * (v->freq * (1.0f - 0.4f * u)) * dt;
                float thud = sinf(v->phase) * 0.5f;
                float grit = snd_noise(&a->rng) * 0.5f * expf(-u * 14.0f);
                s = (thud + grit) * env;
                break;
            }
            case SND_STREAK: {
                float env = expf(-u * 4.0f) * (1.0f - expf(-u * 60.0f));
                float mul = (u < 0.18f) ? 1.0f : (u < 0.36f ? 1.25f : (u < 0.56f ? 1.5f : 2.0f));
                float f1 = v->freq * mul;
                v->phase  += tau * f1 * dt;
                v->phase2 += tau * (f1 * 1.498f) * dt;
                v->phase3 += tau * (v->freq * 2.0f) * dt;
                s = (0.58f * sinf(v->phase) + 0.26f * sinf(v->phase2) + 0.16f * sinf(v->phase3)) * env;
                break;
            }
            case SND_DIE: {
                float env = (1.0f - u) * (1.0f - u);
                float f_inst = v->freq * expf(-u * 1.35f);
                v->phase += tau * f_inst * dt;
                v->phase2 += tau * (f_inst * 0.5f) * dt;
                s = (0.65f * sinf(v->phase) + 0.35f * sinf(v->phase2)) * env;
                break;
            }
            case SND_CLICK: {
                float env = expf(-u * 16.0f);
                v->phase += tau * v->freq * dt;
                s = sinf(v->phase) * env;
                break;
            }
            case SND_WRAP: {
                float env = sinf(u * 3.14159265f);
                float f_inst = v->freq * (1.0f + 0.55f * u);
                v->phase += tau * f_inst * dt;
                float n = snd_noise(&a->rng);
                v->phase3 = v->phase3 * 0.88f + n * 0.12f; // soft lowpass air
                s = (0.35f * sinf(v->phase) + 1.8f * v->phase3) * env;
                break;
            }
            case SND_BONK: {
                float env = expf(-u * 16.0f);
                float f_inst = v->freq * (1.0f + 0.25f * expf(-u * 22.0f));
                v->phase  += tau * f_inst * dt;
                v->phase2 += tau * (f_inst * 2.76f) * dt; // warm wood tap harmonic
                s = (0.72f * sinf(v->phase) + 0.28f * sinf(v->phase2)) * env;
                break;
            }
            case SND_NEWBEST: {
                float env = sinf(fminf(u * 6.0f, 1.0f) * 1.5707f) * expf(-u * 3.0f);
                float mul = (u < 0.16f) ? 1.0f : (u < 0.32f ? 1.25f : (u < 0.48f ? 1.5f : 2.0f));
                float f1 = v->freq * mul;
                v->phase  += tau * f1 * dt;
                v->phase2 += tau * (v->freq * 1.25f) * dt;
                v->phase3 += tau * (v->freq * 1.50f) * dt;
                s = (0.50f * sinf(v->phase) + 0.28f * sinf(v->phase2) + 0.22f * sinf(v->phase3)) * env;
                break;
            }
            case SND_ANGRY: {
                float env = sinf(fminf(u * 8.0f, 1.0f) * 1.5707f) * expf(-u * 2.6f);
                float f_inst = v->freq * (1.0f + 1.8f * u);
                v->phase  += tau * f_inst * dt;
                v->phase2 += tau * (f_inst * 1.498f) * dt;
                float n = snd_noise(&a->rng);
                v->phase3 = v->phase3 * 0.82f + n * 0.18f; // fiery rocket whoosh
                s = (0.52f * sinf(v->phase) + 0.28f * sinf(v->phase2) + 0.85f * v->phase3) * env;
                break;
            }
            case SND_SHIELD: {
                float env = sinf(fminf(u * 6.0f, 1.0f) * 1.5707f) * expf(-u * 4.2f);
                float mul = (u < 0.30f) ? 1.0f : 1.498f;
                v->phase  += tau * (v->freq * mul) * dt;
                v->phase2 += tau * (v->freq * mul * 2.0f) * dt;
                s = (0.72f * sinf(v->phase) + 0.28f * sinf(v->phase2)) * env;
                break;
            }
            case SND_SHIELD_SAVE: {
                float env = sinf(u * 3.14159265f);
                float f_inst = v->freq * (1.0f + 1.25f * u);
                v->phase  += tau * f_inst * dt;
                v->phase2 += tau * (f_inst * 1.5f) * dt;
                s = (0.68f * sinf(v->phase) + 0.32f * sinf(v->phase2)) * env;
                break;
            }
            case SND_LIFE_LOST: {
                float env = sinf(fminf(u * 6.0f, 1.0f) * 1.5707f) * (1.0f - 0.6f * u);
                float f_inst = (u < 0.38f) ? (v->freq * (1.0f - 0.42f * (u / 0.38f))) : (v->freq * (0.65f + 0.65f * ((u - 0.38f) / 0.62f)));
                v->phase  += tau * f_inst * dt;
                v->phase2 += tau * (f_inst * 1.5f) * dt;
                s = (0.70f * sinf(v->phase) + 0.30f * sinf(v->phase2)) * env;
                break;
            }
            case SND_LIFE_UP: {
                float env = sinf(fminf(u * 7.0f, 1.0f) * 1.5707f) * expf(-u * 3.4f);
                float mul = (u < 0.25f) ? 1.0f : (u < 0.50f ? 1.25f : 1.5f);
                v->phase  += tau * (v->freq * mul) * dt;
                v->phase2 += tau * (v->freq * mul * 2.0f) * dt;
                s = (0.76f * sinf(v->phase) + 0.24f * sinf(v->phase2)) * env;
                break;
            }
            case SND_WIND: {
                float env = sinf(u * 3.14159265f);
                float n = snd_noise(&a->rng);
                v->phase3 = v->phase3 * 0.86f + n * 0.14f * (v->freq / 300.0f);
                v->phase  += tau * v->freq * (0.4f + 0.6f * u) * dt;
                s = (1.5f * v->phase3 + 0.30f * sinf(v->phase)) * env;
                break;
            }
            }
            mix += s * v->gain;
            v->t += dt;
        }
        // Soft clip
        out[f] = tanhf(mix);
    }
    return AAUDIO_CALLBACK_RESULT_CONTINUE;
}

static inline void audio_init(AudioSys *a) {
    memset(a, 0, sizeof *a);
    a->rng = 0x9E3779B9u;
    a->sample_rate = 48000;
    AAudioStreamBuilder *b = NULL;
    if (AAudio_createStreamBuilder(&b) != AAUDIO_OK || !b) return;
    AAudioStreamBuilder_setDirection(b, AAUDIO_DIRECTION_OUTPUT);
    AAudioStreamBuilder_setSampleRate(b, 48000);
    AAudioStreamBuilder_setChannelCount(b, 1);
    AAudioStreamBuilder_setFormat(b, AAUDIO_FORMAT_PCM_FLOAT);
    AAudioStreamBuilder_setPerformanceMode(b, AAUDIO_PERFORMANCE_MODE_LOW_LATENCY);
    AAudioStreamBuilder_setSharingMode(b, AAUDIO_SHARING_MODE_SHARED);
    AAudioStreamBuilder_setDataCallback(b, audio_cb, a);
    if (AAudioStreamBuilder_openStream(b, &a->stream) == AAUDIO_OK && a->stream) {
        a->sample_rate = AAudioStream_getSampleRate(a->stream);
        AAudioStream_requestStart(a->stream);
    }
    AAudioStreamBuilder_delete(b);
}

static inline void audio_pause(AudioSys *a) {
    if (a->stream) AAudioStream_requestPause(a->stream);
}

static inline void audio_resume(AudioSys *a) {
    if (a->stream) AAudioStream_requestStart(a->stream);
}

static inline void audio_quit(AudioSys *a) {
    if (a->stream) {
        AAudioStream_requestStop(a->stream);
        AAudioStream_close(a->stream);
        a->stream = NULL;
    }
}

static inline void audio_play(AudioSys *a, SndKind kind, float param) {
    if (!a->stream || atomic_load_explicit(&a->muted, memory_order_relaxed)) return;
    uint32_t head = atomic_load_explicit(&a->q_head, memory_order_relaxed);
    uint32_t tail = atomic_load_explicit(&a->q_tail, memory_order_acquire);
    if ((head - tail) >= SND_QUEUE_CAP) return;
    a->queue[head & (SND_QUEUE_CAP - 1u)] = (SndCmd){ .kind = kind, .param = param };
    atomic_store_explicit(&a->q_head, head + 1u, memory_order_release);
}
