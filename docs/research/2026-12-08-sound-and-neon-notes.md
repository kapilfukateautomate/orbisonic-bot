# Satisfying sound design and neon colour for step-by-step pattern Shorts

Labels used below: **[SOURCED]** = backed by the linked source. **[EST]** = an engineering default or estimate from me, not from a source. Tune these by ear or eye.
Context: 1440x2560 vertical, 25-35 s, numpy/OpenCV on GitHub Actions CPU, audio rendered in numpy from note events (time, pitch 0..1, pan 0..1, velocity 0..1).

## A1. Which sounds suit each event, and what the evidence says (sync, scales, density, rising pitch, panning)

### Takeaway
Use short, soft, pitched percussive sounds (marimba/kalimba/music-box/bell) on one consonant scale (major pentatonic), with the sound starting on the same frame as the visual event and never before it. Thin out dense events so roughly 8-12 onsets a second at most reach the mix. Pan by x with a constant-power law, and end on a held tonic chord. The research backs sync and pentatonic consonance. The density cap and the mapping of sound to event type are my design choices.

### Cited Findings
- Sync: audio and visual inputs are bound into one event within a "temporal binding window" of several hundred ms. The window is asymmetric: perceived simultaneity is usually shifted toward vision leading — [PMC3711231](https://pmc.ncbi.nlm.nih.gov/articles/PMC3711231); [PMC4958503](https://pmc.ncbi.nlm.nih.gov/articles/PMC4958503)
- For a realistic impact event (a hammer hitting a peg), sound and image were judged simultaneous from about 75 ms of audio lead to about 188 ms of audio lag. Speech is more tolerant (about 131 ms lead to 258 ms lag) — [PMC4451240](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4451240/) (taken from a search summary; the exact numbers should be checked in the paper)
- The window is narrower and not trainable when audio leads, and wider when vision leads (Cecere et al., as summarised in search results) — [PMC search results](https://pmc.ncbi.nlm.nih.gov/articles/PMC4802214)
- Pentatonic: the anhemitonic pentatonic leaves out the m2, M7 and tritone (A4/d5) intervals — [Harmony & Musicianship text](https://pressbooks.pub/harmonyandmusicianshipwithsolfege/chapter/pentatonic-music/). Its steps approximate simple frequency ratios, so harmonics of simultaneous notes often coincide and roughness is low (a mailing-list argument, so weaker evidence) — [auditory.org posting](https://auditory.org/postings/2001/302.html)
- Caveat: "no dissonance in any combination" overstates it. Hemitonic pentatonics do contain semitones, and consonance is partly cultural — [Wikipedia: Pentatonic scale](https://www.wikipedia.org/wiki/Pentatone); [Wikipedia: Consonance and dissonance](https://www.wikipedia.org/wiki/Dissonant)
- Density: in fast tone sequences, faster rates and larger pitch jumps make listeners split the sequence into separate streams. Above the "temporal coherence boundary" listeners always hear separate streams instead of one melody — [Micheyl & Oxenham review, PMC2975891](https://pmc.ncbi.nlm.nih.gov/articles/PMC2975891); [Columbia streaming demo, van Noorden 1975](https://www.ee.columbia.edu/~dpwe/classes/e6820-2001-05/matlab/MAD/streamer/streamer.htm). Jones (1976) put a pitch-motion limit near 0.006 semitones/ms — [PMC3282308](https://pmc.ncbi.nlm.nih.gov/articles/PMC3282308)
- Constant-power panning: L = cos(p·π/2)·x, R = sin(p·π/2)·x with p in 0..1. This gives 0.707 (-3 dB) per channel at centre, so loudness stays steady as a sound moves across — [KVR thread](https://www.kvraudio.com/forum/viewtopic.php?p=2082342); [CMU pan laws](https://www.cs.cmu.edu/~music/icm-online/readings/panlaws/); [BU CS583 handout](https://www.cs.bu.edu/fac/snyder/cs583/Handouts/SoundSpacializationAndReverberation.pdf)
- No study has examined "oddly satisfying" videos directly. Leading ideas are a "just right"/completion feeling, symmetry, and predictability or control — [Live Science](https://www.livescience.com/62091-oddlysatisfying-videos-satisfying.html); [Discover](https://www.discovermagazine.com/mind/why-are-oddly-satisfying-videos-sosatisfying); [Wikipedia](https://en.wikipedia.org/wiki/Oddly_satisfying_videos)

### Inferences
- [EST] Put each sound's onset on the exact frame where the visual event lands (frame_index / fps). A 0-20 ms audio lag is acceptable. Never let audio lead: the window is narrowest on that side.
- [EST] Mapping of event to sound:
  - **Dot landing / point placed** → marimba or kalimba pluck. Pitch comes from position or order, quantised to the scale.
  - **Line drawn A→B** → a very quiet sine/triangle glide while the line travels, moving in log-frequency from pitch(A) to pitch(B), at -14 dB relative to the plucks. Then a pluck or bell on arrival at B's pitch. The arrival note is the "satisfying" part. The glide only hints at travel. For moves under 150 ms, skip the glide and play only the arrival pluck.
  - **Ball bounce** → soft sine "pop" with a downward pitch drop. Velocity follows impact speed. Pitch can follow height or wall.
  - **Cell / grain appearing (many, fast)** → tiny "tick" (a short high sine blip or noise burst) at low level. When many appear together, merge them into one louder tick, or turn the batch into one arpeggio note.
  - **Shape / loop completed** → FM bell or music-box note on the tonic, plus a little extra reverb send.
  - **Whole pattern finished** → a resolving tonic chord (I add9, arpeggiated with notes 30-50 ms apart), a 2-4 s ring-out, and a pad swell.
- [EST] Progress and tension: slowly raise the base register over the video, for example move the pitch-map centre up 5-7 semitones across the build. Raise filter brightness and note density toward the climax. Then resolve on the tonic, an octave lower or on the pad root. Using rising pitch as "tension/progress" is common practice; I found no source for it in this session.
- [EST] Density cap: about 8-12 audible onsets/s on average and 16 at peak. Merge events closer than 35 ms (keep the max velocity, add +2 dB). Cap polyphony at about 24 voices by dropping the quietest. Keep successive notes within about 7 semitones (a fifth) at high rates so they stay one stream.
- [EST] Pan range: map x to pan 0.15..0.85, not 0..1. Phone speakers are nearly mono and hard-panned sounds tire listeners on earbuds.

### Gaps
- I found no published number for "notes per second before it becomes noise". The van Noorden boundary values in ms were not retrieved, so the 8-12/s cap is an estimate.
- I found no controlled study comparing timbres (marimba vs bell vs pluck) for "satisfaction".
- No primary source was retrieved for rising pitch as a tension or progress cue in this session.

## A2. Pure-numpy synthesis recipes (pluck, FM bell, marimba, pop, tick, reverb, mixing, loudness)

### Takeaway
All the sounds can be synthesised in numpy from closed-form expressions. Karplus-Strong needs a short per-sample loop, or vectorise it per period. Reverb is cheapest as FFT convolution with a synthetic exponentially decaying noise impulse response. Freeverb constants are known if you want an algorithmic reverb. Normalise to about -14 LUFS using a BS.1770-style K-weighted measurement, then apply a peak limiter to -1 dBTP.

### Cited Findings
- Karplus-Strong: a noise burst fills a delay line of length N = fs/f0. The feedback loop averages adjacent samples, H(z) = (1 + z⁻¹)/2, a one-zero lowpass that makes high frequencies die faster, like a real string. A loss factor ρ < 1 shortens the decay, and a "stretch" factor S changes the decay length — [Stanford, B. Lynn](https://theory.stanford.edu/~blynn/sound/karplusstrong.html); [CCRMA Digitar](https://ccrma.stanford.edu/realsimple/faust_strings/Karplus_Strong_Digitar_Algorithm.html); [Wikipedia](https://www.wikipedia.org/wiki/Karplus-Strong_string_synthesis); [CMU 15-322 ch.12](https://www.cs.cmu.edu/~15322/book/ch12/01.html)
- FM synthesis was introduced by Chowning (~1973). Irrational or non-integer carrier:modulator ratios give inharmonic spectra suited to bells; integer ratios give harmonic tones. 1:1.4 equals 5:7 — [SFU FM tutorial](https://www.sfu.ca/sonic-studio-webdav/handbook/fmtut.html); [CMU FM reading](https://www.cs.cmu.edu/~music/icm-online/readings/fm-synthesis/index.html); [Apple EFM1 docs](https://help.apple.com/mainstage/mac/2.2/en/mainstage/logicproinstruments/chapter_6_section_2.html); [Chowning 1973 paper PDF](https://web.eecs.umich.edu/%7Efessler/course/100/misc/chowning-73-tso.pdf)
- Marimba bars are tuned so the first three modes sit at 1 : 4 : 10. Xylophones use 1 : 3 (and up). Vibraphones use 1 : 4 (: 8) — [Yamaha marimba structure](https://www.yamaha.com/en/musical_instrument_guide/marimba/mechanism/mechanism003.html); [US5686679 patent](https://patentimages.storage.googleapis.com/12/4b/73/67f24c40ad69ae/US5686679.pdf); [EP0723255 patent](https://data.epo.org/publication-server/rest/v1.2/patents/EP0723255NWA2/document.pdf); [HyperPhysics](https://hyperphysics.gsu.edu/hbase/Music/xylo.html). Traditional marimbas only approximate this — [arXiv 1802.10162](https://arxiv.org/pdf/1802.10162)
- Freeverb (tuned for 44.1 kHz, scale delays for other rates): 8 parallel lowpass-feedback combs with lengths 1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617 samples. Then 4 series allpasses with lengths 556, 441, 341, 225. The right channel adds 23 samples to every length — [CCRMA freeverb.ins](https://ccrma.stanford.edu/~byoink/220b/hw3/freeverb.ins); [snd freeverb.rb](https://sources.debian.org/src/snd/26.1-1/freeverb.rb); [JOS Freeverb](https://ccrma.stanford.edu/%7Ejos/pasp/Freeverb.html). Defaults: roomsize = 0.5·0.28 + 0.7 = 0.84 (comb feedback), damping = 0.5·0.4 = 0.2, fixedgain = 0.015 — [JOS Freeverb parameters](https://ccrma.stanford.edu/~jos/Reverb/Freeverb_Parameters.html); [Faust freeverb.dsp](https://sources.debian.org/src/faust/0.9.46-2/benchmark/freeverb.dsp)
- YouTube normalises playback toward about -14 LUFS (reported by Ian Shepherd in 2019; not officially documented by YouTube). It turns loud uploads down but does not turn quiet uploads up. A guide suggests -13 to -15 LUFS — [Meter Plugs blog](https://www.meterplugs.com/blog/2019/09/18/youtube-changes-loudness-reference-to-14-lufs.html); [Production Advice](https://productionadvice.co.uk/youtube-loudness/); [Sweetwater](https://www.sweetwater.com/insync/how-to-master-audio-for-youtube/); [Wikipedia audio normalization](https://en.wikipedia.com/wiki/Audio_normalization)

### Inferences (implementable recipes, all [EST] unless noted)
Global: fs = 48000, float64 buffers, stereo. Scale: major pentatonic, steps [0,2,4,7,9]. Map pitch p in 0..1 to a scale index over 2.5 octaves (about 13 notes): `idx = round(p*12)`; `semis = 12*(idx//5) + steps[idx%5]`; `f = root * 2**(semis/12)`. Roots that work well: D4 = 293.66 Hz or C4 = 261.63 Hz for plucks, an octave lower for bounces. Velocity → gain `g = 10**((-24 + 24*v)/20)`, so v = 1 is 0 dB and v = 0 is -24 dB.

1. **Marimba (dots landing)**: `y = sum(a_k * exp(-t/tau_k) * sin(2π f r_k t))` with r = [1, 4, 10], a = [1.0, 0.30, 0.10], tau = [0.45, 0.10, 0.03] s (scale tau by (440/f)**0.3, so high notes are shorter). Attack: 1.5 ms linear ramp. Length: 1.2 s. Optional "mallet" click: 4 ms of noise × exp(-t/0.002) at -20 dB, lowpassed.
2. **Kalimba / music-box variant**: partials [1, 5.4, 8.9] ([EST], tine-like inharmonic), a = [1, 0.25, 0.08], tau = [0.9, 0.08, 0.03] s. For a music box use a higher register (C5-C7) and tau1 = 1.5 s.
3. **Karplus-Strong pluck**: N = round(fs/f), buffer = uniform(-1,1)·(lowpassed). Loop: `y[n] = x[n] + ρ*0.5*(y[n-N] + y[n-N-1])`, ρ = 0.996 (bright) to 0.99 (short). To soften, pre-filter the noise burst with a 3-tap average, or use a burst of only N samples of filtered noise. Vectorise per block of N samples (`y[k*N:(k+1)*N]` depends only on the previous block) so a pure-Python per-sample loop isn't needed. Fine-tuning needs a fractional-delay allpass; to stay simple, accept the rounding error (under about 10 cents above 300 Hz at 48 kHz).
4. **FM bell (shape complete / final chord)**: `y = A(t)·sin(2π fc t + I(t)·sin(2π fm t))`, fc = f, fm = 1.4·f (the widely used bell ratio) or 3.5·f (glassier). Index I(t) = 6·exp(-t/0.8) + 0.5. A(t) = exp(-t/2.5) with a 2 ms attack. Length: 4-6 s. Add a second carrier at 2·f at -12 dB for a "glass" sheen. Keep I ≤ 8 to avoid harsh aliasing near Nyquist at high f.
5. **Soft pop (ball bounce)**: sine with f(t) = f0·(1 + 0.8·exp(-t/0.015)). Integrate the phase: `phase = 2π·cumsum(f)/fs`. Amplitude: exp(-t/0.06), 0.5 ms attack, 0.25 s length. f0 is about 200-600 Hz, from the scale. Add 2nd harmonic at -15 dB for body.
6. **Tick (grain/cell)**: 2-3 kHz sine × exp(-t/0.006), 20 ms length, or white noise highpassed (first difference) × exp(-t/0.003). Level: -18 dB relative to plucks. Small random ±50 cent detune per tick so repeats don't sound robotic.
7. **Line glide (A→B)**: triangle/sine, f(t) = fA·(fB/fA)**(t/T) (log glide), with a raised-cosine amplitude window, peak at -14 dB under the plucks, duration T = travel time. Then the arrival pluck at fB.
8. **Reverb (cheap, vectorised)**: synthetic impulse response. `t = arange(RT60*fs)/fs`; `ir = randn(len(t)) * 10**(-3*t/RT60)` (60 dB decay at RT60), so -6.91·t/RT60 in natural log. RT60 = 1.8-2.4 s. Use an independent noise IR for L and R (decorrelation gives width). Apply 15-25 ms pre-delay. Make the tail darker with a time-varying lowpass, or by crossfading between the raw IR and a smoothed IR (moving average of about 8 samples) weighted by t/RT60. Normalise the IR to unit energy. Convolve with `np.fft.rfft`/`irfft` using next pow2 length, about 2 s IR × 35 s audio. Wet/dry: 0.2-0.3 wet for plucks, 0.4 for bells. Or Freeverb with the sourced constants above, at 48 kHz scale lengths by 48000/44100.
9. **Mixing & limiting**: sum events into a float buffer. Bus levels: plucks 0 dB, pops -3 dB, ticks -18 dB, glides -14 dB, bells -4 dB, pad -16 dB. Apply a gentle DC/high-pass (one-pole at 30 Hz). Then a limiter: compute `env = maximum of |x| over a 5 ms lookahead window`, gain = min(1, ceiling/env), smooth gain with a 50 ms release (one-pole on 1/gain, in a short loop or via scipy.signal.lfilter if available). Ceiling 10**(-1/20) = 0.891 (-1 dBFS sample peak; true-peak needs 4x oversampling, so -1.5 dBFS sample peak gives a safety margin). A simpler fallback is `y = tanh(1.5x)/tanh(1.5)` after normalising. It is soft, but colours bells.
10. **Loudness to -14 LUFS (BS.1770 method)**: K-weighting is two biquads applied per channel. The 48 kHz coefficients below are the standard published values, written from memory and not fetched in this session, so verify them against ITU-R BS.1770 before use:
    - shelf b = [1.53512485958697, -2.69169618940638, 1.19839281085285], a = [1, -1.69065929318241, 0.73248077421585]
    - highpass b = [1, -2, 1], a = [1, -1.99004745483398, 0.99007225036621]
    Then 400 ms blocks with 75% overlap. Block loudness = -0.691 + 10·log10(mean_sq_L + mean_sq_R). Absolute gate at -70 LUFS, relative gate at (mean of ungated) -10 LU. Integrated = -0.691 + 10·log10(mean of gated block powers). Gain = 10**((-14 - I)/20), then re-limit. If a pip package is allowed in the Actions image, `pyloudnorm` does exactly this. Because the audio is sparse, -14 LUFS may need a lot of gain that the limiter then fights. Aiming at -15/-16 LUFS is fine, since YouTube does not turn quiet videos up but -16 is only slightly quieter.

### Gaps
- I did not retrieve a primary source that names 1:1.4 specifically as Chowning's bell ratio. Only the theory (non-integer ratio → inharmonic, bell-like) is sourced.
- The kalimba partial ratios (5.4, 8.9) and all decay times and levels are estimates.
- The BS.1770 coefficients were not fetched in this session and need verifying.

## A3. Calm background pad/drone in numpy

### Takeaway
A slow, detuned, low-passed drone on the tonic (root + fifth + ninth, sus2/add9 voicing) in the same key as the pentatonic events sits under any pentatonic note without clashing. Build it additively to avoid aliasing, and keep it about 16 dB below the events.

### Cited Findings
- The major pentatonic contains no semitone and no tritone. A tonic drone of scale degrees 1-5-2(9) therefore shares only consonant relations with event notes — [Harmony & Musicianship text](https://pressbooks.pub/harmonyandmusicianshipwithsolfege/chapter/pentatonic-music/)
- A one-zero averaging filter is a gentle lowpass, H(z) = (1+z⁻¹)/2 — [CCRMA Digitar](https://ccrma.stanford.edu/realsimple/faust_strings/Karplus_Strong_Digitar_Algorithm.html)

### Inferences
- [EST] Voicing for root D: D2 73.42, A2 110.0, E3 164.81, A3 220.0 Hz. Add F#3 185.0 Hz at -6 dB for a major colour, or leave it out for an open sus2 sound.
- [EST] Each pad note = 3 voices detuned at -7, 0, +7 cents. Each voice is an additive "soft saw": `sum_{k=1..K} (1/k)·sin(2π k f t + φ_k)`, with K chosen so k·f < 2500 Hz and the harmonics rolled off by `1/(1+(k f / 600)**2)`. This replaces a low-pass at about 600-900 Hz and cannot alias. Use random start phases φ_k.
- [EST] Motion: amplitude LFO at 0.07-0.12 Hz with ±2 dB depth, a different phase per note. Optionally make the brightness cutoff rise from 500 → 1200 Hz over the build and fall back at the resolve. Fade in over 2.5 s and out over 3-4 s. Run the pad through the reverb at 0.5 wet.
- [EST] Calm keys and chords: major pentatonic over a I(add9) or Isus2 drone. For a darker "ice" mood, use minor pentatonic [0,3,5,7,10] over i(add9) (root, 5th, 9th, with no 3rd in the pad). Optionally move the pad to the IV or vi chord in the middle third (vi shares the pentatonic notes) and return to I for the resolve.

### Gaps
- I found no study ranking keys or chords for "calmness". These are conventional choices.

## B1. Neon palettes for dark backgrounds (hex)

### Takeaway
Neon works when 2-4 highly saturated hues sit on a very dark, slightly blue or purple base (not pure black), with one dominant hue, one accent, and a near-white highlight for cores. Published synthwave/cyberpunk palettes follow this pattern: hot magenta/pink + cyan/teal on #0x0x1x-#12xx2x bases.

### Cited Findings
- Published synthwave palettes: Horizon #ff007c #ff9f1c #f7f7ff #3a1c71 #050014. Reactor #120c2c #30206b #ef2675 #f875d1 #48f0e8 — [Filmora cyberpunk palettes](https://filmora.wondershare.com/video-creative-tips/cyberpunk-color-palette.html). Circuit #120A3A #FF3B7F #00F5D4 #FFD166 #2D1B69. Sunset #12002b #ff3d81 #ffb703 #00d1ff #f8f1ff. Neon Arcade #ff2aa3 #00f5ff #7b2cff #ffe600 #0b0b0f — [Media.io retro 80s / cyberpunk palettes](https://www.media.io/color-palette/retro-80s-color-palette.html). Sources differ, so treat these as inspiration.
- Neon colour roundups — [Kittl](https://www.kittl.com/article/neon-colors-for-your-design-asp); [Envato Tuts+](https://design.tutsplus.com/articles/neon-color-palette-inspiration-trending-palettes-and-templates--cms-39479)

### Inferences — 8 palettes of my own [EST], format: background | colours (oldest/dim → newest/hot) | core/white-hot
1. **Cyan-Magenta Classic**: bg #07071A | #00E5FF, #3D7BFF, #FF2BD6 | core #F2FDFF
2. **Synthwave Dusk**: bg #0D0620 | #7A2BFF, #FF2E97, #FF8A3D, #FFD23F | core #FFF4F9
3. **Ice & Silver Neon** (fits an ice theme): bg #050B1A | #1E6BFF, #33D1FF, #9AF4FF, #D9E8FF | core #FFFFFF
4. **Toxic Lime-Teal**: bg #04110F | #00B8A9, #00F5C4, #B8FF3C | core #F4FFE8
5. **Electric Violet**: bg #0A0520 | #4D2BFF, #9B4DFF, #E040FB, #FF7AF5 | core #FBF0FF
6. **Sunset Pink-Orange**: bg #140612 | #FF3D7F, #FF6B4A, #FFA62B, #FFE066 | core #FFF8EC
7. **Aurora**: bg #031018 | #00FFA3, #00D4FF, #7C5CFF, #FF4FD8 | core #F0FFFB
8. **Cool Mono-Cyan** (minimal, calm): bg #03121A | #005F73, #0AC8E8, #7FF6FF | core #FFFFFF
- [EST] How to use: map colour by time or age along the build (gradient through the list, interpolated in a perceptual space such as OKLab, or at least in linear RGB). Rotate palettes per video for variety but keep one per video. Keep backgrounds at about RGB 5-20 with a blue/purple bias, not #000000.

### Gaps
- No source rates specific neon palettes as "most satisfying". The palettes above are design estimates.

## B2. Rendering convincing neon glow in numpy/OpenCV without wash-out or banding

### Takeaway
Render in float32 linear light: a thin near-white core, a coloured mid-line, and 3-4 Gaussian bloom layers of increasing radius, computed on downsampled copies. Add them, then tone-map per pixel while preserving hue (not a per-channel clip), so overlaps don't go flat white. Before 8-bit conversion, add 1-2 LSB triangular dither or light grain, and use a dark navy rather than pure-black base, because YouTube's 8-bit re-encode bands dark gradients.

### Cited Findings
- Bloom practice: combine several Gaussian blurs of different radii and do the wide ones at low resolution (UE3 used 1/4, 1/8, 1/16 resolution) — [Unreal bloom docs](https://dev.epicgames.com/documentation/unreal-engine/bloom-in-unreal-engine). Use a mip chain that halves the size per level — [pmndrs postprocessing](https://pmndrs.github.io/postprocessing/manual/demos/light-shadow/bloom). Use separable horizontal+vertical Gaussian passes composited additively — [NVIDIA Bloom sample](https://docs.nvidia.com/gameworks/content/gameworkslibrary/graphicssamples/opengl_samples/bloomsample.htm); [LearnOpenGL bloom](https://learnopengl.com/advanced-lighting/bloom). Threshold in linear space before tone mapping, and keep float buffers so values >1 survive — [GameDev.net shaderlab](https://gamedev.net/shaderlab/15-separable-blur-and-bloom/); [luma.gl bloom](https://luma.gl/docs/api-reference/shadertools/shader-passes/bloom)
- Banding comes mainly from 8-bit depth, and YouTube's low-bitrate re-encode makes it worse. Light grain or noise (about 1-5% in editor terms) breaks up bands. Check the uploaded result in dark scenes — [Adobe community thread](https://community.adobe.com/t5/after-effects-discussions/minimize-compression-artifacts-in-dark-areas/td-p/9153101); [Boris FX banding](https://borisfx.com/blog/learn-how-to-handle-banding-in-video/); [Cloudinary glossary](https://cloudinary.com/glossary/color-banding); [Apple discussions](https://discussions.apple.com/thread/4941786)

### Inferences (recipe, [EST] numbers for a 1440x2560 frame)
1. Work in float32 linear RGB: `lin = (srgb/255)**2.2`. Keep an emission buffer E (H×W×3), cleared or decayed per frame (trail persistence: `E *= 0.92` per frame at 30 fps gives about a 0.4 s trail).
2. Draw each stroke twice into E with `cv2.line`/`cv2.circle` on float images using `cv2.LINE_AA`:
   - colour pass: width 6 px, colour = palette colour × intensity 1.0-1.5 (HDR > 1 is fine);
   - core pass: width 2 px, colour = mix(colour, white, 0.65) × 1.5. This gives the "white-hot" centre.
   - New or active segments get ×2 intensity that decays to ×1 over about 0.5 s ("hot head").
3. Bloom: `b1 = GaussianBlur(E, σ=6)` at full res. `b2 = GaussianBlur(down2(E), σ=8)` (about σ 16 effective). `b3 = GaussianBlur(down4(E), σ=12)` (about σ 48). `b4 = GaussianBlur(down8(E), σ=16)` (about σ 128). Upsample with cv2.resize INTER_LINEAR. `glow = 0.9·b1 + 0.6·b2 + 0.35·b3 + 0.15·b4`. Downsampling keeps CPU cost low; use `cv2.pyrDown`.
4. Composite: `L = bg_lin + E + glow`.
5. Hue-preserving tone map: `m = L.max(axis=2, keepdims=True)`; `L *= (1 - exp(-1.2·m)) / max(m, 1e-6)`. Overlaps then saturate toward the colour rather than to flat white. A touch of white in cores comes from the core pass. Alternative: Reinhard on luminance only.
6. Background: base colour (e.g. #07071A) plus a very soft radial vignette, brighter centre about +4/255. Avoid large smooth gradients spanning under 10 code values (they band).
7. Back to sRGB: `out = 255·L**(1/2.2)`. Add triangular dither `(rand()+rand()-1)·1.0` (±1 LSB) before `np.clip(...).astype(uint8)`. Or add static film grain σ ≈ 1.5/255, varying per frame. Keep the background floor ≥ about 8/255 in every channel so the encoder doesn't crush it into blocky black.
8. Encode: yuv420p, CRF 16-18, `-tune film` or grain-preserving settings. A higher-bitrate upload and 1440p width gets YouTube's better codec tier (VP9/AV1 for ≥1440p uploads is widely reported but not verified here).

### Gaps
- No source gives exact blur radii or weights for a "neon" look. All numbers above are estimates to tune visually.
- That YouTube serves a better codec for 1440p+ uploads is widely repeated but was not verified in this session.

## B3. Colour, attention and retention in short-form, and colour-blind friendliness

### Takeaway
The evidence is thin and mostly about thumbnails, not in-video colour. One webcam study linked higher saturation, warmer colours and lower brightness to more attention. A correlational TikTok cover study found orange and purple covers had the highest engagement. For colour-blind viewers, separate elements by luminance as well as hue, and avoid red-vs-green as the only contrast.

### Cited Findings
- Realeyes: thumbnails with warmer colours, higher saturation and lower brightness were linked to about 16%, 17% and 26% more attention (webcam attention tracking; one vendor study) — [Realeyes blog](https://blog.realeyesit.com/boost-video-attention-by-using-a-happy-frame-thumbnail)
- Adobe Express analysis of 300 TikTok covers: orange- and purple-dominant covers had the highest average engagement rates (correlational) — [Adobe Express](https://www.adobe.com/express/learn/blog/best-tiktok-cover-image)
- Practitioner advice is to raise saturation and use complementary colours for contrast — [Vimeo thumbnail guide](https://vimeo.com/blog/post/video-thumbnail-ultimate-guide)
- Okabe-Ito colour-blind-safe set: #E69F00 #56B4E9 #009E73 #F0E442 #0072B2 #D55E00 #CC79A7 #000000. Advice: don't encode information by colour alone — [ConceptViz Okabe-Ito reference](https://conceptviz.app/blog/okabe-ito-palette-hex-codes-complete-reference); [Siegal lab NYU](https://siegal.bio.nyu.edu/color-palette/); [ggokabeito](https://malcolmbarrett.r-universe.dev/ggokabeito/doc/manual.html)
- "Oddly satisfying" appeal is linked to symmetry, order and completion (theory, not directly studied) — [Live Science](https://www.livescience.com/62091-oddlysatisfying-videos-satisfying.html)

### Inferences
- [EST] Neon pairs that also work for colour-blind viewers: cyan/blue vs magenta/pink, and blue vs orange/yellow. These differ on the blue-yellow axis and in luminance, which survives the common red-green deficiencies. Avoid pairing pure red #FF0000 with green #00FF00 as the only distinction. Give "old" vs "new" segments different brightness (age fade) as well as different hue.
- [EST] Use saturated hues only on the strokes (under about 15-25% of the frame area). The dark base keeps contrast high, and full-frame saturated colour feels harsh and compresses badly.
- [EST] Consider warm accents (orange/pink) at the climax or completion moment, given the warm/saturated attention finding. This is a weak, thumbnail-based extrapolation.

### Gaps
- No peer-reviewed study found on in-video colour saturation vs retention for Shorts. The evidence is thumbnail-only and vendor or correlational.
- Colour-blind simulation of the specific neon palettes above was not done. Running them through a CVD simulator (e.g. Machado 2009 matrices) is recommended.
