/* Writes one message that the user approved into the site's own box. It never presses Send, Post or Place bid: the user does that. */
(job) => {
  const all = (sel, root = document, out = []) => { root.querySelectorAll(sel).forEach(e => out.push(e)); root.querySelectorAll('*').forEach(e => e.shadowRoot && all(sel, e.shadowRoot, out)); return out; };
  const seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 4 && r.height > 4 && s.visibility != 'hidden' && s.display != 'none' && !e.disabled; };
  const words = e => (e.innerText || e.textContent || e.value || '').replace(/\s+/g, ' ').trim(), name = e => [e.getAttribute('aria-label'), e.placeholder, e.getAttribute('aria-placeholder'), e.name, e.id, e.getAttribute('data-placeholder')].join(' ');
  const flat = s => String(s).replace(/\s+/g, ' ').trim(), key = flat(job.text).slice(0, 60), has = e => flat(e.value ?? e.innerText ?? '').includes(key);
  const text = document.body.innerText || '', host = location.hostname.replace(/^www\./, ''), out = (state, more = {}) => ({ state, url: location.href, host, ...more });
  if (document.readyState == 'loading') return out('wait');
  const boxes = all('textarea,[contenteditable="true"],[contenteditable=""],[contenteditable="plaintext-only"]').filter(seen), mine = boxes.find(has);
  const done = /\b(your )?(message|reply|comment|post|bid|proposal|offer) (was |has been |is )?(sent|posted|placed|submitted|published)\b|\bbid placed\b/i;
  if (job.was && !mine) return out(all('[role=alert],[role=status],[class*=toast i],h1,h2').some(e => seen(e) && done.test(words(e))) || flat(all('main,article,shreddit-comment,[role=main],[role=article],body').map(e => e.innerText || '').join(' ')).includes(key) ? 'sent' : 'gone');
  if (/blocked by network security/i.test(text)) return out('blocked');
  if (/prove your humanity|verify (that )?you are (a )?human|are you a robot/i.test(document.title + ' ' + text.slice(0, 700)) && text.length < 1500) return out('robot');
  const press = all('button,a,[role=button],input[type=submit]').filter(seen), pick = rx => press.find(b => rx.test(words(b)) || rx.test(b.getAttribute('aria-label') || ''));
  const login = all('input[type=password]').some(seen) || /\/(login|signin|sign_in|signup|register|users\/sign_in)\b/i.test(location.pathname);
  const mark = box => { let e = box, b; for (let i = 0; i < 12 && e && !b; i++, e = e.parentElement || e.getRootNode()?.host) b = all('button,[role=button],input[type=submit]', e).filter(x => x.getBoundingClientRect().width > 4).find(x => /^(send|send message|reply|comment|post|place bid|submit|submit (bid|proposal)|envoyer.*|publier.*)$/i.test(words(x) || x.getAttribute('aria-label') || '')); if (b) { b.style.outline = '4px solid #ff8a3d'; b.style.outlineOffset = '3px'; b.scrollIntoView({ block: 'center' }); } return b ? words(b) || b.getAttribute('aria-label') : ''; };
  if (mine) return out('filled', { button: mark(mine) });
  if (job.look) return out(login || pick(/^(log in|sign in|sign up|create account)$/i) ? 'login' : 'nobox');
  if (login) return out('login');
  const put = (e, v) => {
    e.focus();
    if ('value' in e) { Object.getOwnPropertyDescriptor(e.tagName == 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype, 'value').set.call(e, v); e.dispatchEvent(new InputEvent('input', { bubbles: true, composed: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }
    else { const d = new DataTransfer(); d.setData('text/plain', v); const taken = !e.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true, composed: true })); if (!taken && !has(e)) document.execCommand('insertText', false, v); }
  };
  const box = boxes.filter(e => !/search|query|captcha|g-recaptcha/i.test(name(e)) && !(e.value || '').trim()).sort((a, b) => /comment|reply|message|proposal|description|bid|offer|write/i.test(name(b)) - /comment|reply|message|proposal|description|bid|offer|write/i.test(name(a)))[0];
  if (!box) {
    const open = !job.opened && pick(/^(reply|add a comment|join the conversation|write (your )?reply|write a comment.*|leave a comment|comment|bid on this project|place a bid|bid now|send (a )?message|start chat|r[ée]pondre|faire une offre)$/i);
    if (open) { open.click(); return out('opening'); }
    return out(pick(/^(log in|sign in|sign up|log in \/ sign up|create account|connexion|se connecter|s'inscrire)$/i) ? 'login' : 'nobox');
  }
  const fields = all('input').filter(seen), field = rx => fields.find(e => rx.test(name(e) + ' ' + (e.labels?.[0]?.innerText || '')) && !/search/i.test(name(e)));
  if (job.subject) { const s = field(/subject|title/i); if (s && !s.value) put(s, job.subject); }
  if (job.amount) { const a = field(/bid ?amount|amount|budget|price|montant/i); if (a) put(a, String(job.amount)); }
  if (job.days) { const d = field(/period|deliver|days|d[ée]lai/i); if (d) put(d, String(job.days)); }
  put(box, job.text);
  return out('typed');
}
