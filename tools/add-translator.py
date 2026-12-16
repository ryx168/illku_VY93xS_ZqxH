"""Add the language menu (Google Website Translator, no plugin) to every exported page.

Conan's choice (12-16): widget only, no separate language pages, languages in HIS order:
English (original), French, Spanish, Traditional Chinese, Simplified Chinese, Japanese,
Korean, Vietnamese, Indonesian, Punjabi.

Google's own menu sorts languages alphabetically, so it stays hidden and drives the
translation; the visible menu is our own <select> in Conan's order. Choosing a language
sets Google's googtrans cookie and drives Google's hidden menu (translates in place, no
reload); choosing English clears the cookie and reloads the original page. The cookie also
keeps the language while the visitor clicks to other pages.

Runs in tools/wp-save.sh after rewrite-form.py, so it survives every editor publish and
needs nothing in WordPress. Idempotent: a page that already has the menu is left alone.
"""
import io, os, re, sys

ROOT = sys.argv[1]
MARK = 'id="hons-lang"'

LANGS = [  # (Google code, name shown in its own language)
    ("en", "English"),
    ("fr", "Français"),
    ("es", "Español"),
    ("zh-TW", "繁體中文"),
    ("zh-CN", "简体中文"),
    ("ja", "日本語"),
    ("ko", "한국어"),
    ("vi", "Tiếng Việt"),
    ("id", "Bahasa Indonesia"),
    ("pa", "ਪੰਜਾਬੀ"),
]

OPTIONS = "".join('<option value="%s"%s>%s</option>' % (c, ' lang="%s"' % c, n) for c, n in LANGS)
INCLUDED = ",".join(c for c, _ in LANGS if c != "en")

SNIPPET = """<!-- hons-lang: language menu (tools/add-translator.py) -->
<style>
.hons-lang{display:inline-flex;align-items:center;margin:0 12px 0 0;font:13px/1.2 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.hons-lang select{appearance:auto;height:32px;padding:4px 8px;border:1px solid rgba(255,255,255,.75);border-radius:16px;background:#fff;color:#222;cursor:pointer;max-width:150px;font:inherit}
.hons-lang label{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
#hons-lang{position:fixed;top:10px;right:10px;z-index:99999;margin:0}
#hons-lang:empty{display:none}
#google_translate_element{display:none!important}
iframe.skiptranslate,.goog-te-banner-frame,#goog-gt-tt,.goog-te-balloon-frame,.VIpgJd-ZVi9od-ORHb-OEVmcd,.VIpgJd-ZVi9od-aZ2wEe-wOHMyf{display:none!important}
body{top:0!important}
.goog-text-highlight{background:none!important;box-shadow:none!important}
@media (max-width:600px){.hons-lang{margin-right:6px}.hons-lang select{max-width:118px;height:30px;font-size:13px}}
</style>
<div id="hons-lang" class="hons-lang notranslate" translate="no"></div>
<div id="google_translate_element" class="notranslate"></div>
<script>
function honsGT(){new google.translate.TranslateElement({pageLanguage:'en',includedLanguages:'%(included)s',autoDisplay:false},'google_translate_element');}
(function(){
  var OPTS='%(options)s';
  var m=document.cookie.match(/(?:^|;\\s*)googtrans=\\/en\\/([^;]+)/);
  var cur=m?decodeURIComponent(m[1]):'en';
  function setCookie(v){
    var host=location.hostname.replace(/^www\\./,''), val=v==='en'?'':'/en/'+v,
        exp=v==='en'?'; expires=Thu, 01 Jan 1970 00:00:00 GMT':'';
    document.cookie='googtrans='+val+'; path=/'+exp;
    if(host.indexOf('.')>0)document.cookie='googtrans='+val+'; path=/; domain=.'+host+exp;
  }
  function choose(v){
    cur=v; setCookie(v);
    var all=document.querySelectorAll('select.hons-lang-sel');
    for(var k=0;k<all.length;k++)all[k].value=v;
    var c=document.querySelector('#google_translate_element select.goog-te-combo');
    if(v!=='en'&&c){c.value=v;c.dispatchEvent(new Event('change'));}
    else{location.reload();}
  }
  function make(id){
    var w=document.createElement('div');
    w.className='hons-lang notranslate'; w.setAttribute('translate','no');
    w.innerHTML='<label for="'+id+'">Language</label><select id="'+id+'" class="hons-lang-sel" aria-label="Language / \u8a9e\u8a00">'+OPTS+'</select>';
    var s=w.querySelector('select'); s.value=cur;
    s.addEventListener('change',function(){choose(s.value);});
    return w;
  }
  // Top of the page, inside the theme header: just before the search icon on desktop
  // (normal and sticky header), just before the menu button on phone.
  var spots=document.querySelectorAll(
    'header .site-header-primary-section-right > .ast-header-search,' +
    '#ast-mobile-header .site-header-primary-section-right [data-section="section-header-mobile-trigger"]');
  for(var k=0;k<spots.length;k++)spots[k].parentNode.insertBefore(make('hons-lang-sel-'+k),spots[k]);
  // No theme header found (theme changed?): a small menu fixed at the top right instead.
  if(!spots.length)document.getElementById('hons-lang').appendChild(make('hons-lang-sel-x'));
})();
</script>
<script src="https://translate.google.com/translate_a/element.js?cb=honsGT" async></script>
<!-- /hons-lang -->
""" % {"options": OPTIONS, "included": INCLUDED}


# Keep the brand name "Hon's" untranslated (Google turned it into ਮਾਨਯੋਗ / "honourable"
# in Punjabi). Only visible text is touched: never tags or attributes, and never the
# inside of <title>, <script>, <style>, <textarea>, <option> or <select>, which cannot
# hold markup.
# The spaces next to the name go INSIDE the span: Google drops a text node's edge
# spaces when it translates it ("About Hon's" came out as "À proposHon's").
BRAND = re.compile(r"[ \t]?Hon(?:'|\u2019|&#039;|&#39;|&#8217;|&rsquo;)s[ \t]?", re.I)
TAG = re.compile(r"(<[^>]*>)")
RAW = ("title", "script", "style", "textarea", "option", "select")
BRAND_CLS = 'class="notranslate hons-brand"'


def protect_brand(h):
    if BRAND_CLS in h:
        return h, 0  # already done
    parts = TAG.split(h)
    skip = None
    n = 0
    for k, part in enumerate(parts):
        if k % 2:  # a tag
            m = re.match(r"<\s*(/?)\s*([a-zA-Z0-9]+)", part)
            if m:
                name = m.group(2).lower()
                if skip is None and not m.group(1) and name in RAW:
                    skip = name
                elif skip == name and m.group(1):
                    skip = None
            continue
        if skip or not part.strip():
            continue
        new, c = BRAND.subn(lambda mm: '<span %s translate="no">%s</span>' % (BRAND_CLS, mm.group(0)), part)
        if c:
            parts[k] = new
            n += c
    return "".join(parts), n

added = 0
brands = 0
scanned = 0
for dirpath, _dirs, files in os.walk(ROOT):
    for name in files:
        if not name.endswith(".html"):
            continue
        p = os.path.join(dirpath, name)
        h = io.open(p, encoding="utf-8", errors="replace").read()
        scanned += 1
        h2, c = protect_brand(h)
        brands += c
        if MARK not in h2:
            i = h2.lower().rfind("</body>")
            if i >= 0:  # fragments / redirect stubs have no body
                h2 = h2[:i] + SNIPPET + h2[i:]
                added += 1
        if h2 != h:
            io.open(p, "w", encoding="utf-8", newline="\n").write(h2)

print("  language menu: %d page(s) scanned, %d got the menu, %d \"Hon's\" kept untranslated" % (scanned, added, brands))
