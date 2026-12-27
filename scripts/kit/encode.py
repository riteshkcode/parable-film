"""encode.py - frames to film.

Frames are piped straight into ffmpeg as raw RGB, so a 1080x1920 film never
touches the disk as thousands of PNGs.
"""

import subprocess


def encoder(path, w, h, fps, audio=None, crf=18, preset="medium"):
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h),
           "-r", str(fps), "-i", "-"]
    if audio:
        cmd += ["-i", audio]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def web_encode(src, dst, crf=24, width=720):
    """A smaller copy for a page that plays in the browser on a phone."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src,
                    "-vf", "scale=%d:-2" % width,
                    "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    "-c:a", "aac", "-b:a", "128k", dst], check=True)
    return dst


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration,size:stream=width,height,r_frame_rate,codec_name",
                          "-of", "default=nw=1", path],
                         capture_output=True, text=True).stdout
    return out.strip()
