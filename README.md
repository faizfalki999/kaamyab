# Kaamyab

Kaamyab is a free Windows app for freelancers. It finds people who need your work, writes the reply with you, and makes your profiles look right.

It is for video editors, animators, designers, illustrators, photo editors, voice artists, writers, social media managers, web developers, automation builders, virtual assistants, translators and tutors.

## Install

1. Download `Kaamyab-Setup.exe` from the [latest release](https://github.com/faizfalki999/kaamyab/releases/latest) and open it.
2. Windows may say it does not know this app, because the file is not signed. Press **More info**, then **Run anyway**, only if you downloaded it from this page.
3. Press **Install**, then **Open Kaamyab**.

You do not need Python, an account or a paid AI. Kaamyab downloads its own AI once: 1.3, 2.7 or 5.7 GB, whichever fits your computer.

You need 64-bit Windows 11, or Windows 10 with Microsoft Edge WebView2.

## What it does

- **Reads your CV** and asks a few questions about your work and price.
- **Finds requests** in open job feeds every two hours. When you open Reddit, X or Facebook beside it, it reads the posts on your screen and keeps the ones that fit you.
- **Writes a reply** from what the client said and what you have really done. It never invents work, numbers or results.
- **Rates your profiles** on X, Reddit and Facebook out of 100, and says what to fix.
- **Makes a banner, a bio and posts** from your own work.
- **Checks offers** for common scam signs.
- **Keeps count** of messages, answers and money, and reminds you to write again.

## Early version

This is the first release. Profile ratings and sending were tested on practice copies of X and Reddit, not on the real sites, and it has run on one computer so far. If something is wrong, please open an issue.

## What it does not do

It never presses Send or Post, because sites close accounts that programs run. It opens the page, fills in the words and shows you the button.

It cannot promise you a client.

## Your data

Your CV, replies and client list stay in `%LOCALAPPDATA%\Kaamyab` on your computer. There is no Kaamyab server. You sign in on the real sites, and Kaamyab never sees your password. The app contacts only the public job feeds, the AI download page, and the sites you open. Job feeds receive the kind of work you chose as a search word.

## Build it yourself

Put `python-3.12.10-embed-amd64.zip` (as `python.zip`), a Windows Vulkan build of llama.cpp (as `llama.zip`) and the `pypdf` wheel in `parts`, then run:

```
python build.py
python -m unittest discover tests
```

The free parts Kaamyab uses are listed in `LICENSES.txt`.
