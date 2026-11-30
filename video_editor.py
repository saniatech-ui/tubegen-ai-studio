import os
import re
import math
import subprocess
import imageio_ffmpeg


class VideoEditor:
    def __init__(self):
        self.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        self.temp_dir = "temp"
        self.output_dir = "output"
        os.makedirs(self.temp_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

    def get_media_duration(self, media_path: str) -> float:
        if not media_path or not os.path.exists(media_path):
            return 15.0
        cmd = [self.ffmpeg, "-i", media_path]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", proc.stderr)
        if match:
            hrs, mins, secs = int(match.group(1)), int(match.group(2)), float(match.group(3))
            total = hrs * 3600 + mins * 60 + secs
            if total > 0.5:
                return total
        return 15.0

    def _format_srt_time(self, seconds: float) -> str:
        hrs = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int(round((seconds - int(seconds)) * 1000))
        return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"

    def generate_subtitles(self, audio_path: str, project_tag: str = "latest", fallback_script: str = "") -> str:
        srt_path = os.path.join(self.output_dir, f"captions_{project_tag}.srt")
        duration = self.get_media_duration(audio_path)

        clean_script = re.sub(r"\[.*?\]|\(.*?\)|[*#_]", "", fallback_script or "").strip()
        words = clean_script.split()
        if not words:
            words = ["Watch", "till", "the", "end", "for", "the", "full", "story."]

        chunk_size = 4
        chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]
        per_chunk = max(0.8, duration / max(1, len(chunks)))

        lines = []
        curr = 0.0
        for idx, text in enumerate(chunks, start=1):
            start_t = curr
            end_t = min(duration, curr + per_chunk)
            if end_t <= start_t:
                end_t = start_t + 0.8
            lines.append(f"{idx}\n{self._format_srt_time(start_t)} --> {self._format_srt_time(end_t)}\n{text.upper()}\n")
            curr = end_t

        with open(srt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return srt_path

    def _prepare_segment(self, src_path: str, seg_path: str, target_dur: float, w: int, h: int, idx: int) -> bool:
        """Normalize any Pixabay MP4 clip or image into an exact-resolution 30fps silent H.264 segment."""
        vf_base = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},fps=30,format=yuv420p"
        )
        if src_path.lower().endswith((".mp4", ".mov", ".mkv", ".webm")):
            cmd = [
                self.ffmpeg, "-y",
                "-stream_loop", "-1",
                "-i", src_path,
                "-t", f"{target_dur:.2f}",
                "-vf", vf_base,
                "-an",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                seg_path,
            ]
        else:
            frames = max(30, int(math.ceil(target_dur * 30)))
            zoom_dir = "min(zoom+0.0008,1.12)" if idx % 2 == 0 else "max(1.12-0.0008*on,1.0)"
            vf_img = (
                f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
                f"crop={w*2}:{h*2},"
                f"zoompan=z='{zoom_dir}':d={frames}:s={w}x{h}:fps=30,"
                f"format=yuv420p"
            )
            cmd = [
                self.ffmpeg, "-y",
                "-loop", "1",
                "-i", src_path,
                "-t", f"{target_dur:.2f}",
                "-vf", vf_img,
                "-an",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                seg_path,
            ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res.returncode == 0 and os.path.exists(seg_path) and os.path.getsize(seg_path) > 1000

    def create_video(
        self,
        audio_path: str,
        visual_paths: list,
        srt_path: str = None,
        resolution: tuple = (1080, 1920),
        bg_music_path: str = None,
        music_volume: float = 0.14,
        watermark_text: str = "",
        add_subtle_sfx: bool = True,
        project_tag: str = "latest",
    ) -> str:
        w, h = resolution
        total_dur = max(3.0, self.get_media_duration(audio_path))
        valid_sources = [p for p in (visual_paths or []) if p and os.path.exists(p)]
        if not valid_sources:
            raise ValueError("No valid visual clips or images found to render.")

        seg_dur = max(2.0, total_dur / len(valid_sources))
        norm_segments = []

        for idx, src in enumerate(valid_sources):
            seg_file = os.path.join(self.temp_dir, f"norm_seg_{project_tag}_{idx}.mp4")
            if self._prepare_segment(src, seg_file, seg_dur, w, h, idx):
                norm_segments.append(seg_file)

        if not norm_segments:
            raise RuntimeError("FFmpeg could not process any visual clip.")

        concat_list = os.path.join(self.temp_dir, f"concat_{project_tag}.txt")
        with open(concat_list, "w", encoding="utf-8") as f:
            for seg in norm_segments:
                safe_p = os.path.abspath(seg).replace("\\", "/")
                f.write(f"file '{safe_p}'\n")

        merged_no_subs = os.path.join(self.temp_dir, f"merged_{project_tag}.mp4")
        output_path = os.path.join(self.output_dir, f"TubeGen_{project_tag}.mp4")

        # Merge normalized video segments + voiceover (and optional background music)
        if bg_music_path and os.path.exists(bg_music_path):
            vol = max(0.05, min(0.5, music_volume))
            merge_cmd = [
                self.ffmpeg, "-y",
                "-f", "concat", "-safe", "0", "-i", concat_list,
                "-i", audio_path,
                "-stream_loop", "-1", "-i", bg_music_path,
                "-filter_complex", f"[2:a]volume={vol}[bg];[1:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-t", f"{total_dur:.2f}",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k",
                merged_no_subs,
            ]
        else:
            merge_cmd = [
                self.ffmpeg, "-y",
                "-f", "concat", "-safe", "0", "-i", concat_list,
                "-i", audio_path,
                "-map", "0:v", "-map", "1:a",
                "-t", f"{total_dur:.2f}",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k",
                merged_no_subs,
            ]

        subprocess.run(merge_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not os.path.exists(merged_no_subs) or os.path.getsize(merged_no_subs) < 2000:
            raise RuntimeError("Failed to merge video segments with voiceover.")

        # Burn Gold/White styled captions onto final MP4
        if srt_path and os.path.exists(srt_path):
            esc_srt = os.path.abspath(srt_path).replace("\\", "/").replace(":", "\\:")
            style = (
                "FontName=Arial,FontSize=18,Bold=1,"
                "PrimaryColour=&H0037AFD4,OutlineColour=&H00000000,"
                "BackColour=&H80000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=55"
            )
            sub_cmd = [
                self.ffmpeg, "-y",
                "-i", merged_no_subs,
                "-vf", f"subtitles='{esc_srt}':force_style='{style}'",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
                "-c:a", "copy",
                output_path,
            ]
            res = subprocess.run(sub_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if res.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 2000:
                return output_path

        # Fallback if subtitle filter fails on special characters: return clean merged video
        os.replace(merged_no_subs, output_path)
        return output_path

    def split_into_viral_shorts(self, source_video_path: str, project_tag: str = "short") -> list:
        """Split any long-form video into 3 high-retention 9:16 vertical Shorts."""
        if not os.path.exists(source_video_path):
            return []

        total_dur = self.get_media_duration(source_video_path)
        clip_len = min(45.0, max(12.0, total_dur / 3.2))
        starts = [0.0, max(0.0, total_dur * 0.35), max(0.0, total_dur - clip_len)]

        short_files = []
        for idx, st_sec in enumerate(starts, start=1):
            out_short = os.path.join(self.output_dir, f"viral_short_{project_tag}_{idx}.mp4")
            vf_916 = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p"
            cmd = [
                self.ffmpeg, "-y",
                "-ss", str(round(st_sec, 2)),
                "-i", source_video_path,
                "-t", str(round(clip_len, 2)),
                "-vf", vf_916,
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
                "-c:a", "aac", "-b:a", "160k",
                out_short,
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(out_short):
                short_files.append(out_short)
        return short_files