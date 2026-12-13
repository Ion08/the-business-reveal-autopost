# In This Town: The Argument Guinness Put Its Name On

An original animated dramatization for The Business Reveal. The street, pub, print room, characters and dialogue are illustrative. The events are based on [Guinness World Records' account of the book's origin](https://www.guinnessworldrecords.com/news/2022/9/why-was-the-guinness-world-records-book-first-published-714607).

The project-local In This Town toolkit is adapted from playlikemen/roblox-reels-skill, upstream commit fd5397d9f4dd28640caabd70c4ccf7bcf8c03047; see the installed skill's license and notices. All animation, voices, music and sound effects are generated for this episode.

Render: Node 20+, Python with kokoro-onnx, numpy and soundfile, and FFmpeg. Put kokoro-en.onnx and kokoro-voices.bin in KOKORO_MODEL_DIR. Run npm ci, python voice.py, then npx remotion render src/index.ts Town out/video.mp4 --gl=swangle --muted. Combine out/video.mp4 with mix.wav using FFmpeg; normalize audio and enable MP4 faststart. The optional local-loopback.cjs is for container network-interface handling only.
