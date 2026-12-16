# Replace the YouTube cookies file

A step-by-step guide for renewing the cookies that let the production server fetch YouTube transcripts. No developer background needed. Technical background: [PRODUCTION_GUIDE.md §15](PRODUCTION_GUIDE.md#15-youtube-cookies--transcripts).

## When to do this

Do this when GitHub emails you that the **Scheduled Jobs** run failed with **"YouTube cookies need replacing"**, or when new lessons stop getting transcripts. Cookies usually last weeks to a couple of months. They die early if you sign out of the throwaway account or change its password.

It takes about 10 minutes. You need your Mac, the throwaway Google account's login, and a terminal on the server.

> **Never use your main Google account.** The cookies file works like a password: don't commit it, email it, upload it anywhere, or share it.

## Part 1: Export fresh cookies (on your Mac)

1. **Install the extension once.** In Chrome, install **"Get cookies.txt LOCALLY"** from the Chrome Web Store. Open its details (puzzle icon → the extension → Manage extension) and switch on **"Allow in Incognito"**.
2. **Open a private window:** File → New Incognito Window.
3. **Sign in:** go to youtube.com and sign in with the **throwaway** account. Play any video for a few seconds.
4. **Export:** click the extension's icon, set the format to **Netscape**, and click **Export**. A file downloads to your Downloads folder.
5. **Rename it** in Finder → Downloads to exactly `youtube_cookies.txt`. If an old file with that name is there, delete the old one first.
6. **Close the private window without signing out.** Signing out kills the cookies you just exported.

## Part 2: Copy the file as text (on your Mac)

1. Open the **Terminal** app.
2. Paste this and press Enter:

   ```bash
   base64 -b 76 -i ~/Downloads/youtube_cookies.txt | pbcopy
   ```

   If nothing is printed, it worked: the file is now on your clipboard as text.

   If it says **"No such file"**, the file isn't in Downloads under that name. Type `base64 -b 76 -i ` (with a space at the end), drag the file from Finder into the Terminal window, type ` | pbcopy`, and press Enter.

## Part 3: Put it on the server

1. **Open a terminal on the server** the way you normally do. You're in the right place when the line starts with `ubuntu@ip-`.
2. **Start receiving the file.** Paste this line and press Enter:

   ```bash
   base64 -d > ~/youtube_cookies.txt <<'END'
   ```

3. **Paste:** press **Cmd+V**. Many lines of random letters appear.
4. **Finish:** press Enter, type `END`, and press Enter again.
5. **Check it arrived:**

   ```bash
   head -n 1 ~/youtube_cookies.txt
   ```

   It should print `# Netscape HTTP Cookie File` or similar. If it prints gibberish or an error, start Part 2 again.

6. **Swap it in and restart the backend.** Paste this whole block at once:

   ```bash
   cd ~/youto
   sudo install -o 10001 -g 10001 -m 600 ~/youtube_cookies.txt secrets/youtube_cookies.txt
   rm ~/youtube_cookies.txt
   docker compose -f docker-compose.prod.yml up -d --force-recreate backend
   ```

   This replaces the old file, makes it readable only by the app (user 10001 inside the container), deletes the temporary copy, and restarts the backend so it uses the new cookies. Wait about 20 seconds.

## Part 4: Test, then catch up on missed lessons

1. **Test one video:**

   ```bash
   docker compose -f docker-compose.prod.yml exec -T backend python -m app.tasks.backfill_transcripts --limit 1
   ```

   - **Good:** the last line shows `'completed': 1`, or `'no_transcript': 1` (that video simply has no captions).
   - **Bad:** `'blocked': 1`. The cookies didn't work. Repeat Part 1 carefully: private window, and close it without signing out.
   - **`0 lessons to try`:** every lesson already has a transcript. You're done.

2. **Catch up on lessons that were blocked while the cookies were dead.** The 6-hourly retry gives up on a lesson after 3 blocked attempts, so run this once. It works in the background, one video every 20 seconds, and keeps going if you close the window:

   ```bash
   nohup docker compose -f docker-compose.prod.yml exec -T backend python -m app.tasks.backfill_transcripts --limit 500 > ~/backfill.log 2>&1 &
   ```

3. **Check on it later:**

   ```bash
   tail -n 5 ~/backfill.log
   ```

   It's finished when the last line says `Transcript backfill finished`.

## Part 5: Clean up on your Mac

- Copy any other text, so the cookies leave your clipboard.
- Delete `youtube_cookies.txt` from Downloads, or move it somewhere private. You'll export a fresh one next time anyway.

## If something goes wrong

- **"Permission denied" on the `sudo` line:** make sure you ran `cd ~/youto` first and that you're on the server (the line starts with `ubuntu@`).
- **The test says "blocked" even with fresh cookies:** YouTube may have flagged the throwaway account. Create a new throwaway Google account and repeat from Part 1.
- **Turn the cookies off completely:**

  ```bash
  sudo rm ~/youto/secrets/youtube_cookies.txt
  docker compose -f docker-compose.prod.yml up -d --force-recreate backend
  ```

  The site keeps working; new lessons just won't get transcripts.
