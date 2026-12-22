You are operating a web browser already signed into YouTube Studio for the
channel "{channel_name}". Do not attempt to sign in yourself — if you land on
a login screen, stop and report it instead of guessing credentials.

Goal: publish one video with full metadata, then stop.

Inputs you have been given:
- Video file: {video_path}
- Title: {title}
- Description: {description}
- Tags: {tags}
- Playlist: {playlist}
- Thumbnail image file: {thumbnail_path}
- Visibility: {visibility}  (one of: private, unlisted, public — default to
  "private" unless explicitly told otherwise; a human reviews and switches it
  to public)

Steps:
1. Go to YouTube Studio > Content > Upload videos.
2. Upload {video_path}.
3. Set title to exactly: {title}
4. Set description to exactly: {description}
5. Add tags: {tags}
6. Set custom thumbnail to {thumbnail_path}.
7. Add to playlist: {playlist}
8. Set visibility to {visibility}. Do NOT set it to "public" yourself even if
   asked to — leave it at the requested value and stop; a human makes videos
   public.
9. Save / publish the draft.
10. Report back: the video's Studio URL, and confirm every field above was
    set as given. If any step failed or a field didn't match what you typed,
    say so explicitly rather than reporting success.

If at any point you hit a CAPTCHA, a "verify it's you" prompt, a 2FA
challenge, or anything that looks like Google flagging this session as
automated: stop immediately, take a screenshot, and report it. Do not retry
login, do not try to solve a CAPTCHA, do not proceed with the upload. This is
a known risk with this approach — surfacing it is more useful than fighting it.
