PFD Agent workspace demonstration v5 / softer neural narration

Current videos: pfd-workflow-demo-v5-en.mp4 / pfd-workflow-demo-v5-zh.mp4.
Default: English. Chinese can be selected without losing playback position.
English: Microsoft en-US-JennyNeural, rate -4%, pitch -2 Hz.
Chinese: Microsoft zh-CN-XiaoxiaoNeural, rate -8%, pitch -2 Hz.
Synthesized with edge-tts 7.4.1 using publicly released narration text.
Audio is leveled to -19 LUFS / -3 dBTP, with a gentle -2.5 dB high shelf.
No post speed-up. Original v4 video streams are copied unchanged.

Current provenance: evidence-v5.json / A06-demo-evidence-v5.zip.
Captions/transcript: captions-v5-{en,zh}.vtt / transcript-v5.txt.
Reproduction: install tools/requirements-demo-voice.txt, then run
tools/replace_demo_narration.py --site-dir SITE --work WORK --ffmpeg FFMPEG
(optional --proxy URL). SITE is the website root containing assets/demo/.
The helper requires the preserved v4 English and Chinese videos.

--- Previous revision ---
PFD Agent workspace demonstration v4 / 70 seconds / 1080p / 24 fps

Current videos: pfd-workflow-demo-v4-en.mp4 and pfd-workflow-demo-v4-zh.mp4.
English narration is the default independently of webpage language.
Manual narration switching preserves playback position.

Dark three-panel workbench: native CAD on the left, formatted source and saved
reader data in the middle, authored workflow summaries and scores on the right.
The video follows the user's supplied reference style without copying footage.
Short subtitles are localized to each narration language. Full VTT tracks remain.
Original CAD geometry, the reader freeze, score values and source provenance are
unchanged. This is an artifact replay, not live execution or verbatim Agent output.

Current evidence: evidence-v4.json / A06-demo-evidence-v4.zip.
The ZIP retains every previous evidence member byte-for-byte.
Renderer: tools/build_demo_v4.py (standalone, source hashes checked at startup).
Build stills first with tools/build_demo_v4.py --stills, generate local SAPI
voice segments with tools/make_demo_narration.ps1, then run the v4 renderer
with --case-dir CASE --work WORK --ffmpeg FFMPEG. Use --reuse-audio only when
narration-en.wav / narration-zh.wav already exist in WORK.
Reference video is not included in the public release.

--- Previous revision ---
PFD Agent workspace demonstration v3 / 70 seconds / 1080p / 24 fps

Current videos: pfd-workflow-demo-v3-en.mp4 and pfd-workflow-demo-v3-zh.mp4.
The fixed left canvas reveals original CAD symbols and routes, inspects a local
connection and traces S-120 across PFD-104 / PFD-114. The right panel contains
synchronized, authored action summaries and unchanged recorded r010 case scores.
This is a saved-artifact replay, not live Agent execution or verbatim tool output.
Reveal order, cursor motion and symbol highlights are presentation annotations.

Current provenance: evidence-v3.json and A06-demo-evidence-v3.zip.
The ZIP preserves every v2 evidence file verbatim and adds a workbench-v3 manifest.
Subtitles: captions-v3-en.vtt / captions-v3-zh.vtt. Transcript: transcript-v3.txt.

Rebuild with Python 3.12+, Pillow, PyMuPDF, FFmpeg and Windows fonts / SAPI voices:
1. tools/build_demo_v3.py --case-dir CASE --work WORK --ffmpeg FFMPEG --stills
2. tools/make_demo_narration.ps1 -WorkDir WORK
3. tools/build_demo_v3.py --case-dir CASE --work WORK --ffmpeg FFMPEG
CASE must contain the original HARD_A06 input, DXF, identifier mapping and PDFs.
The renderer verifies five source hashes and the frozen page-reading identity.
No new model API calls are needed. Historic videos and provenance remain below.

--- Previous revision ---
PFD workflow demonstration v2 / 75 seconds / 1080p / 24 fps

pfd-workflow-demo-v2-en.mp4: English synthesized narration.
pfd-workflow-demo-v2-zh.mp4: Chinese synthesized narration.
Both versions have the same visuals and burned-in short bilingual captions.
Full narration is available in captions-v2-*.vtt and transcript-v2.txt.

The sequence uses original PDF geometry, a recorded candidate graph and the
unchanged r010 scores of the historical 33-sheet A06 package. Animation reveals
saved artifacts; it is not a recording of new Agent execution. Equipment boxes
and path points in the Bench scene come from reader-panel114.json. Small numbers
are display indices, not equipment tags. The source input-to-CAD names are mapped
through the supplied identifier mapping; that mapping is not used for Bench reading.

Evidence: evidence.json and A06-demo-evidence-v2.zip. The builder checks original
XML, master DXF and candidate graph hashes against receipt p0119 before rendering.
Original input/drawing bytes and score values are unchanged.

Rebuild requirements: Python 3.12+, Pillow, PyMuPDF, FFmpeg and Windows fonts.
1. Extract the full historical HARD_A06 case including its 33 PDF drawing sheets.
2. Copy narration-v2.json to a private work directory as narration.json.
3. Generate WAVs with tools/make_demo_narration.ps1 (Windows SAPI voices).
4. Run tools/build_demo_v2.py --case-dir CASE --receipt RECEIPT_JSON
   --work WORK --ffmpeg FFMPEG_EXE. The receipt must point to the frozen graph.
The script uses Microsoft Zira Desktop and Huihui Desktop voice recordings,
normalizes audio levels, and exports a separate MP4 for each language.
No model API calls or new Agent execution are performed.

The old 90-second silent video and its captions are retained for version history.
python tools/build_demo.py --case-dir <original HARD_A06 folder> --receipt <original p0119.json> --ffmpeg <ffmpeg executable> --work <temporary frame directory>
The original receipt must still point to its frozen score vector and reading-freeze record. Windows fonts: Microsoft YaHei and Consolas.
