# In This Town: Michelin and the free road guide
The Business Reveal's first test of the project-local `roblox-reels` skill. The fictional driver illustrates [Michelin’s published history](https://guide.michelin.com/kr/en/article/features/history-michelin-guide), not a historical reenactment.

Adapted from playlikemen/roblox-reels-skill at fd5397d9f4dd28640caabd70c4ccf7bcf8c03047. See `.agents/skills/roblox-reels/LICENSE` and notices. Three.js/Remotion for video; Kokoro for two voices; synthesized music and effects. No upstream audio tracks are used.

To reproduce, install Node 20+, Python 3.10+, FFmpeg, and the `kokoro-onnx`, `numpy`, and `soundfile` Python packages. Set `KOKORO_MODEL_DIR` to a local folder containing `kokoro-en.onnx` and `kokoro-voices.bin`. No tokens are required.
   
    npm ci --ignore-scripts
    python voice.py
    mkdir -p out
    npx remotion render src/index.ts Town out/video.mp4 --gl=swangle --muted
    ffmpeg -i out/video.mp4 -i mix.wav -c:v copy -af loudnorm=I=-16:TP=-1.5:LRA=8,aresample=48000 -c:a aac -movflags +faststart -shortest out/reel.mp4

Run the render without the loopback shim on normal hosts. The optional local-loopback.cjs is only for containers where Node cannot list interfaces but loopback is available.
