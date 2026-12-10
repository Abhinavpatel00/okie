// bounce.slang — Bounce Up Mobile: Sunlit Storybook Valley shaders (mugfx/mobile vk_mobile ABI)

[[vk::binding(0, 0)]] Texture2D    g_t0; // paper (in sky) / scene (in bloom/comp)
[[vk::binding(1, 0)]] Texture2D    g_t1; // bloom (in comp)
[[vk::binding(7, 0)]] Texture2D    g_t7; // atlas or font (in sprite/ui)

[[vk::binding(0, 1)]] SamplerState g_samp_lin;
[[vk::binding(1, 1)]] SamplerState g_samp_rep;

struct FrameData {
    float4 sky_top;
    float4 sky_mid;
    float4 sky_hor;
    float4 hill_far;
    float4 hill_near;
    float4 cloud_col;
    float4 params;    // x: time, y: altitude_m, z: star_alpha, w: aurora_alpha
    float4 view;      // x: world_w, y: world_h, z: cam_y, w: shake_y
    float4 screen;    // x: sw, y: sh, z: scale, w: flash
    float4 season_fx; // x: petal_vis, y: snow_vis, z: monsoon_vis, w: warm_mote_vis
};
[[vk::binding(1, 3)]] ConstantBuffer<FrameData> g_fd;

struct Push {
    float4 view;   // x: sw, y: sh, z: scale, w: world_h
    float4 cam;    // x: cam_x, y: cam_y, z: shake_x, w: shake_y
    float4 extra;  // x: bloom_w, y: tx, z: ty, w: is_srgb
    uint   u0;     // 0: world sprite, 1: ui sprite/sdf/text
    uint   u1;
    uint   u2;
    uint   u3;
};
[[vk::push_constant]] Push push;

struct ScreenOut {
    float4 clip : SV_Position;
    float2 uv   : TEXCOORD0;
};

float2 pre_rotate_ndc(float2 ndc, uint rot_mode) {
    if (rot_mode == 1u) return float2(-ndc.y,  ndc.x);
    if (rot_mode == 2u) return float2(-ndc.x, -ndc.y);
    if (rot_mode == 3u) return float2( ndc.y, -ndc.x);
    return ndc;
}

[shader("vertex")]
ScreenOut vs_screen(uint vid : SV_VertexID) {
    ScreenOut o;
    float2 uv = float2((vid << 1) & 2u, vid & 2u);
    o.uv   = uv;
    o.clip = float4(pre_rotate_ndc(uv * 2.0 - 1.0, push.u2), 0.0, 1.0);
    return o;
}

float hash21(float2 p) {
    p = frac(p * float2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return frac(p.x * p.y);
}

// ---- OKLAB COLOR SPACE HELPERS ----
float3 srgb_to_lin(float3 c) {
    return pow(max(c, float3(0.0, 0.0, 0.0)), float3(2.2, 2.2, 2.2));
}

float3 lin_to_srgb(float3 c) {
    return pow(max(c, float3(0.0, 0.0, 0.0)), float3(1.0 / 2.2, 1.0 / 2.2, 1.0 / 2.2));
}

float3 lin_to_oklab(float3 c) {
    float l = 0.4122214708 * c.r + 0.5363325363 * c.g + 0.0514459929 * c.b;
    float m = 0.2119034982 * c.r + 0.6806995451 * c.g + 0.1073969566 * c.b;
    float s = 0.0883024619 * c.r + 0.2817188376 * c.g + 0.6299787005 * c.b;
    float l_ = pow(max(l, 1e-6), 1.0 / 3.0);
    float m_ = pow(max(m, 1e-6), 1.0 / 3.0);
    float s_ = pow(max(s, 1e-6), 1.0 / 3.0);
    return float3(
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    );
}

float3 oklab_to_lin(float3 c) {
    float l_ = c.x + 0.3963377774 * c.y + 0.2158037573 * c.z;
    float m_ = c.x - 0.1055613458 * c.y - 0.0638541728 * c.z;
    float s_ = c.x - 0.0894841775 * c.y - 1.2914855480 * c.z;
    float l = l_ * l_ * l_;
    float m = m_ * m_ * m_;
    float s = s_ * s_ * s_;
    return float3(
        +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    );
}

float3 lerp_oklab(float3 a_srgb, float3 b_srgb, float t) {
    float3 a_ok = lin_to_oklab(srgb_to_lin(a_srgb));
    float3 b_ok = lin_to_oklab(srgb_to_lin(b_srgb));
    return saturate(lin_to_srgb(oklab_to_lin(lerp(a_ok, b_ok, t))));
}

float hill_wave(float x, float f1, float f2, float p1, float p2) {
    return 0.58 * sin(x * f1 + p1) + 0.42 * sin(x * f2 + p2);
}

float cloud_band(float2 uv, float scroll_x, float base_y, float amp, float freq) {
    float x = uv.x * freq + scroll_x;
    float puffs = abs(sin(x * 3.14159)) * 0.55 + abs(sin(x * 6.28318 + 1.1)) * 0.30 + abs(cos(x * 1.7 + 0.4)) * 0.25;
    float top_edge = base_y - amp * puffs;
    float bot_edge = base_y + amp * 0.52 + 0.012 * sin(x * 4.5);
    float top_m = smoothstep(top_edge - 0.008, top_edge + 0.008, uv.y);
    float bot_m = 1.0 - smoothstep(bot_edge - 0.014, bot_edge + 0.014, uv.y);
    return top_m * bot_m;
}

[shader("fragment")]
float4 fs_sky(ScreenOut i) : SV_Target0 {
    float2 uv = i.uv;
    float t   = g_fd.params.x;
    float alt = g_fd.params.y;
    float star_vis   = g_fd.params.z;
    float aurora_vis = g_fd.params.w;

    // 3-stop sunlit atmospheric sky gradient in Oklab color space
    float g_hi = smoothstep(0.0, 0.56, uv.y);
    float g_lo = smoothstep(0.42, 1.0, uv.y);
    float3 col = lerp_oklab(g_fd.sky_top.rgb, g_fd.sky_mid.rgb, g_hi);
    col = lerp_oklab(col, g_fd.sky_hor.rgb, g_lo);

    // Warm sunlit disc & soft atmospheric aura (drifts gradually down into sunset as you climb)
    float2 aspect = float2(g_fd.screen.x / max(g_fd.screen.y, 1.0), 1.0);
    float sun_vis = clamp(1.0 - max(0.0, alt - 950.0) / 450.0, 0.0, 1.0);
    if (sun_vis > 0.01) {
        float2 sun_pos = float2(0.81, clamp(0.35 + alt * 0.00044, 0.25, 0.85));
        float d_sun = length((uv - sun_pos) * aspect);
        float halo = exp(-d_sun * 3.4) * 0.34;
        float disc = 1.0 - smoothstep(0.052, 0.058, d_sun);
        float3 sun_col = lerp(float3(1.0, 0.95, 0.80), float3(1.0, 0.72, 0.44), clamp(alt / 1000.0, 0.0, 1.0));
        col += sun_col * halo * sun_vis;
        col = lerp(col, float3(1.0, 0.97, 0.84), disc * 0.68 * sun_vis);
    }

    // Stars appear only as sky transitions into sunset/cosmos (> 600m)
    if (star_vis > 0.01) {
        float parallax_y = alt * 0.025;
        [unroll]
        for (int layer = 0; layer < 2; layer++) {
            float scale = (layer == 0) ? 26.0 : 42.0;
            float2 st = float2(uv.x * aspect.x, uv.y - parallax_y * (layer == 0 ? 0.5 : 1.0)) * scale;
            float2 cell = floor(st);
            float2 f    = frac(st) - 0.5;
            float rnd   = hash21(cell + float(layer) * 71.3);
            if (rnd > 0.85) {
                float2 off = float2(hash21(cell + 13.7), hash21(cell + 29.1)) - 0.5;
                float dist = length(f - off * 0.55);
                float rad  = (layer == 0) ? 0.095 : 0.068;
                float star = 1.0 - smoothstep(rad * 0.35, rad, dist);
                float twink = 0.55 + 0.45 * sin(t * (1.6 + rnd * 2.4) + rnd * 31.4);
                float h_fade = 1.0 - smoothstep(0.15, 0.88, uv.y);
                float3 s_col = lerp(float3(0.86, 0.92, 1.0), float3(1.0, 0.93, 0.78), frac(rnd * 17.0));
                col += s_col * star * twink * star_vis * (0.35 + 0.65 * h_fade);
            }
        }
    }

    // Soft Boreal Aurora in upper cosmos (> 1150m)
    if (aurora_vis > 0.01) {
        float w1 = sin(uv.x * 5.2 + t * 0.35) * 0.065 + sin(uv.x * 11.3 - t * 0.22) * 0.025;
        float band1 = exp(-abs(uv.y - (0.30 + w1)) * 11.0);
        float w2 = cos(uv.x * 4.1 - t * 0.28) * 0.075;
        float band2 = exp(-abs(uv.y - (0.44 + w2)) * 9.0);
        float3 aur1 = float3(0.32, 0.92, 0.76);
        float3 aur2 = float3(0.46, 0.68, 0.98);
        float curtain = 0.6 + 0.4 * sin(uv.x * 18.0 + t * 0.8);
        col += (aur1 * band1 + aur2 * band2 * 0.7) * aurora_vis * curtain * 0.30;
    }

    // Sculpted layered storybook clouds (two parallax bands drifting slowly)
    float cloud_fade = clamp(1.0 - max(0.0, alt - 1050.0) / 450.0, 0.0, 1.0);
    if (cloud_fade > 0.01) {
        float cy1 = fmod(0.56 + alt * 0.00024, 1.35);
        float m1 = cloud_band(float2(uv.x, uv.y), t * 0.012, cy1, 0.055, 1.45);
        float3 c1_col = lerp(g_fd.cloud_col.rgb * 0.90, g_fd.cloud_col.rgb, 1.0 - smoothstep(cy1 - 0.04, cy1 + 0.03, uv.y));
        col = lerp(col, c1_col, m1 * 0.45 * cloud_fade);

        float cy2 = fmod(0.75 + alt * 0.00038, 1.35);
        float m2 = cloud_band(float2(uv.x, uv.y), -t * 0.008 + 1.4, cy2, 0.068, 1.15);
        float3 c2_col = lerp(g_fd.cloud_col.rgb * 0.92, float3(1.0, 0.98, 0.95), 1.0 - smoothstep(cy2 - 0.05, cy2 + 0.03, uv.y));
        col = lerp(col, c2_col, m2 * 0.60 * cloud_fade);
    }

    // Distant rolling hills + seasonal ridge silhouettes + misty valley separation
    float ridge_fade = clamp(1.0 - alt / 460.0, 0.0, 1.0);
    if (ridge_fade > 0.01) {
        float snow_vis = g_fd.season_fx.y;
        float far_y  = 0.79 + alt * 0.00060 + 0.060 * hill_wave(uv.x, 3.6, 8.2, 0.7, 2.4);
        float near_y = 0.88 + alt * 0.00105 + 0.052 * hill_wave(uv.x, 4.9, 10.6, 2.2, 0.9);
        // Sharper alpine peaks when in Winter Frost
        float peak = abs(frac(uv.x * 2.5 + 0.2) - 0.5) * 0.14;
        far_y  -= peak * snow_vis;
        near_y -= peak * 0.8 * snow_vis;

        float m_far  = smoothstep(far_y - 0.003, far_y + 0.003, uv.y);
        float m_near = smoothstep(near_y - 0.003, near_y + 0.003, uv.y);
        col = lerp(col, g_fd.hill_far.rgb,  m_far  * ridge_fade);
        float mist = exp(-abs(uv.y - near_y) * 28.0) * 0.25 * ridge_fade;
        col = lerp(col, g_fd.sky_hor.rgb, mist);
        col = lerp(col, g_fd.hill_near.rgb, m_near * ridge_fade);
        // Crisp snow cap highlight along winter ridges
        if (snow_vis > 0.02) {
            float cap = smoothstep(near_y - 0.003, near_y + 0.002, uv.y) * (1.0 - smoothstep(near_y + 0.016, near_y + 0.028, uv.y));
            col = lerp(col, float3(0.95, 0.98, 1.0), cap * snow_vis * ridge_fade * 0.85);
        }
    }

    // Seasonal background atmospheric particles (bokeh petals / winter snow / monsoon mist / warm motes)
    float petal_vis = g_fd.season_fx.x;
    float snow_vis2 = g_fd.season_fx.y;
    float mons_vis  = g_fd.season_fx.z;
    float mote_vis  = g_fd.season_fx.w;
    if (petal_vis + snow_vis2 + mote_vis > 0.02) {
        float2 st = float2(uv.x * aspect.x * 9.0 + sin(uv.y * 5.0 + t * 0.7) * 0.25, uv.y * 9.0 - t * 0.35);
        float2 cell = floor(st);
        float2 f = frac(st) - 0.5;
        float rnd = hash21(cell + 19.3);
        if (rnd > 0.72) {
            float2 off = float2(hash21(cell + 3.1), hash21(cell + 7.7)) - 0.5;
            float2 d = f - off * 0.45;
            float ang = t * (1.2 + rnd) + rnd * 12.0;
            float cs = cos(ang), sn = sin(ang);
            float2 rd = float2(d.x * cs - d.y * sn, d.x * sn + d.y * cs);
            float shape = (snow_vis2 > petal_vis)
                ? (1.0 - smoothstep(0.06, 0.14, length(d)))
                : (1.0 - smoothstep(0.06, 0.16, length(rd * float2(0.8, 1.45))));
            float3 pcol = lerp(float3(1.0, 0.76, 0.86), float3(1.0, 0.88, 0.62), step(0.5, mote_vis));
            pcol = lerp(pcol, float3(0.94, 0.98, 1.0), snow_vis2);
            float vis = max(petal_vis, max(snow_vis2, mote_vis));
            col = lerp(col, pcol, shape * vis * 0.42);
        }
    }
    if (mons_vis > 0.02) {
        float streak = sin((uv.x * 18.0 + uv.y * 6.0) - t * 4.5) * 0.5 + 0.5;
        float fine = step(0.94, hash21(floor(float2(uv.x * 48.0 + uv.y * 16.0, uv.y * 12.0 - t * 3.0))));
        col += float3(0.70, 0.92, 0.96) * fine * streak * mons_vis * 0.18;
        // Subtle post-rain prism rainbow arc in the upper sky
        float2 rc = (uv - float2(0.5, 0.72)) * aspect;
        float rr = length(rc);
        float arc_m = exp(-pow((rr - 0.56) * 26.0, 2.0)) * (1.0 - smoothstep(0.45, 0.72, uv.y));
        float band = clamp((rr - 0.52) / 0.08, 0.0, 1.0);
        float3 rb = lerp_oklab(float3(1.0, 0.55, 0.65), float3(0.55, 0.92, 1.0), band);
        col += rb * arc_m * mons_vis * 0.14;
    }

    // Subtle cold-press paper tooth (<= 2.2% contrast)
    float2 puv = (uv * g_fd.screen.xy) / 256.0;
    float tooth = g_t0.SampleLevel(g_samp_rep, puv, 0.0).r - 0.5;
    col *= 1.0 + tooth * 0.036;

    return float4(saturate(col), 1.0);
}

// ---- SPRITE, SDF UI & TEXT ----

struct SpriteIn {
    [[vk::location(0)]] float4 pos_uv : TEXCOORD0;
    [[vk::location(1)]] float4 color  : TEXCOORD1;
    [[vk::location(2)]] float4 fx     : TEXCOORD2;
    [[vk::location(3)]] float4 extra  : TEXCOORD3;
};

struct SpriteOut {
    float4 clip  : SV_Position;
    float2 uv    : TEXCOORD0;
    float4 color : TEXCOORD1;
    float4 fx    : TEXCOORD2;
    float4 extra : TEXCOORD3;
};

[shader("vertex")]
SpriteOut vs_sprite(SpriteIn v) {
    SpriteOut o;
    float2 wp = v.pos_uv.xy;
    if (push.u0 == 1u) {
        float2 ndc = (wp / push.view.xy) * 2.0 - 1.0;
        o.clip = float4(pre_rotate_ndc(ndc, push.u2), 0.0, 1.0);
    } else {
        float2 sp = float2(wp.x * push.view.z + push.cam.z,
                           (wp.y - push.cam.y) * push.view.z + push.cam.w);
        float2 ndc = (sp / push.view.xy) * 2.0 - 1.0;
        o.clip = float4(ndc.x, ndc.y, 0.0, 1.0);
    }
    o.uv    = v.pos_uv.zw;
    o.color = v.color;
    o.fx    = v.fx;
    o.extra = v.extra;
    return o;
}

float sd_round_box(float2 p, float2 b, float r) {
    float2 q = abs(p) - b + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

[shader("fragment")]
float4 fs_sprite(SpriteOut i) : SV_Target0 {
    if (i.fx.x > 0.5 && i.fx.x < 1.5) {
        float2 half_ext = float2(i.fx.w, i.extra.x);
        float2 p = i.uv * half_ext;
        float  rad = min(i.fx.y, min(half_ext.x, half_ext.y));
        float  d = sd_round_box(p, half_ext - 1.5, rad);
        float  aa = max(fwidth(d), 0.8);
        float  fill_a = 1.0 - smoothstep(-aa * 0.5, aa * 0.5, d);
        if (fill_a < 0.002) discard;

        float t_grad = saturate(i.uv.y * 0.5 + 0.5);
        float3 fill_col = i.color.rgb * lerp(1.05, 0.92, t_grad);

        float bw = i.fx.z;
        if (bw > 0.1) {
            float border_m = smoothstep(-bw - aa * 0.5, -bw + aa * 0.5, d);
            fill_col = lerp(fill_col, i.extra.yzw, border_m);
        }
        float a = fill_a * i.color.a;
        return float4(fill_col * a, a);
    }

    float4 t = g_t7.Sample(g_samp_lin, i.uv);
    float a = t.a * i.color.a;
    if (a < 0.003) discard;

    float3 rgb = min(t.rgb / max(t.a, 0.01), float3(1.5, 1.5, 1.5)) * i.color.rgb;
    if (i.fx.x < 0.5) {
        rgb = lerp(rgb, float3(1.0, 0.99, 0.92), saturate(i.fx.y));
    }
    return float4(rgb * a, a);
}

// ---- SOFT-BODY MOCHI SPROUT SPIRIT & SCARF TRAIL ----

struct BlobIn {
    [[vk::location(0)]] float4 pos_uv  : TEXCOORD0;
    [[vk::location(1)]] float4 g_mode  : TEXCOORD1;
    [[vk::location(2)]] float4 col_top : TEXCOORD2;
    [[vk::location(3)]] float4 col_bot : TEXCOORD3;
};

struct BlobOut {
    float4 clip    : SV_Position;
    float2 uv      : TEXCOORD0;
    float4 g_mode  : TEXCOORD1;
    float4 col_top : TEXCOORD2;
    float4 col_bot : TEXCOORD3;
};

[shader("vertex")]
BlobOut vs_blob(BlobIn v) {
    BlobOut o;
    float2 wp = v.pos_uv.xy;
    float2 sp = float2(wp.x * push.view.z + push.cam.z,
                       (wp.y - push.cam.y) * push.view.z + push.cam.w);
    float2 ndc = (sp / push.view.xy) * 2.0 - 1.0;
    o.clip    = float4(ndc.x, ndc.y, 0.0, 1.0);
    o.uv      = v.pos_uv.zw;
    o.g_mode  = v.g_mode;
    o.col_top = v.col_top;
    o.col_bot = v.col_bot;
    return o;
}

[shader("fragment")]
float4 fs_blob(BlobOut i) : SV_Target0 {
    if (i.g_mode.w > 0.5) {
        float edge = 1.0 - smoothstep(0.35, 1.0, abs(i.g_mode.z));
        float a = edge * i.col_top.a;
        if (a < 0.003) discard;
        return float4(i.col_top.rgb * a, a);
    }

    // Creamy sunlit Mochi Spirit with warm peach-honey belly shadow & #261C38 ink contour
    float e  = i.g_mode.z;
    float fw = max(fwidth(e), 0.015);
    float alpha = 1.0 - smoothstep(1.0 - fw, 1.0 + fw * 0.5, e);
    if (alpha < 0.003) discard;

    float2 g = i.g_mode.xy;
    float t_vert = saturate(g.y * 0.5 + 0.5);
    float3 col = lerp(i.col_top.rgb, i.col_bot.rgb, smoothstep(0.15, 0.96, t_vert));

    // Warm rim bounce on lower-right
    float away = saturate(dot(g, float2(0.55, 0.83)) * 0.75 + 0.25);
    float rim = smoothstep(0.45, 0.88, e);
    col = lerp(col, float3(0.95, 0.66, 0.52), rim * away * 0.35);

    // Sunlit glossy mochi highlight on upper-left
    float hl = smoothstep(0.46, 0.88, dot(g, float2(-0.56, -0.82))) * (1.0 - smoothstep(0.22, 0.78, e));
    col = lerp(col, float3(1.0, 1.0, 0.98), hl * 0.55);

    // Crisp #261C38 warm espresso-plum ink outline
    float3 ink = float3(0.149, 0.110, 0.220);
    float ink_m = smoothstep(0.84 - fw, 0.86 + fw * 0.3, e);
    col = lerp(col, ink, ink_m);

    return float4(col * alpha, alpha);
}

// ---- QUARTER-RES BLOOM PREFILTER & COMPOSITE ----

float3 bloom_tap(float2 uv, float2 off, float2 tx) {
    float3 c = g_t0.SampleLevel(g_samp_lin, uv + off * tx, 0.0).rgb;
    float lum = dot(c, float3(0.32, 0.58, 0.10));
    float blue_bias = max(0.0, c.b - max(c.r, c.g));
    float w = smoothstep(0.86, 1.08, lum - blue_bias * 0.45);
    return c * w;
}

[shader("fragment")]
float4 fs_bloom_pre(ScreenOut i) : SV_Target0 {
    float2 tx = push.extra.yz;
    float3 c  = bloom_tap(i.uv, float2( 0.0,  0.0), tx) * 0.36;
    c += (bloom_tap(i.uv, float2(-1.0, -1.0), tx) +
          bloom_tap(i.uv, float2( 1.0, -1.0), tx) +
          bloom_tap(i.uv, float2(-1.0,  1.0), tx) +
          bloom_tap(i.uv, float2( 1.0,  1.0), tx)) * 0.16;
    return float4(c, 1.0);
}

[shader("fragment")]
float4 fs_composite(ScreenOut i) : SV_Target0 {
    float3 col   = g_t0.SampleLevel(g_samp_lin, i.uv, 0.0).rgb;
    float2 btx   = push.extra.yz;
    float3 bloom = (g_t1.SampleLevel(g_samp_lin, i.uv + float2(-0.6, -0.6) * btx, 0.0).rgb +
                    g_t1.SampleLevel(g_samp_lin, i.uv + float2( 0.6, -0.6) * btx, 0.0).rgb +
                    g_t1.SampleLevel(g_samp_lin, i.uv + float2(-0.6,  0.6) * btx, 0.0).rgb +
                    g_t1.SampleLevel(g_samp_lin, i.uv + float2( 0.6,  0.6) * btx, 0.0).rgb) * 0.25;

    col += bloom * push.extra.x;

    // Gentle sunny edge framing
    float2 d = i.uv - 0.5;
    float vig = 1.0 - dot(d, d) * 0.14;
    col *= vig;

    col = lerp(col, float3(1.0, 0.98, 0.92), g_fd.screen.w);

    col = saturate(col);
    if (push.u3 == 1u) {
        col = pow(col, float3(2.2, 2.2, 2.2));
    }
    return float4(col, 1.0);
}
