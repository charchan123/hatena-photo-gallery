"""python -m design43.hatena <decorated output> > candidate.html"""
from . import header, current_photos, HERE
from pathlib import Path
import sys
import json


def candidate(root):
    photos = current_photos(root, json.loads((root/'portal-data.json').read_text('utf8')))
    css = (HERE/'forest.css').read_text('utf8').split('/* Journal cover */')[0]
    css += (HERE/'hatena.css').read_text('utf8')
    js = (HERE/'forest.js').read_text('utf8').split('  if (!document.body')[0]+'})();'
    return ('<!-- C43 BEGIN -->\n<style>'+css+'</style>\n'+header(photos['cover'],'diary',host=True)
            +'''<script>
if (document.querySelector('#top-editarea .k-head')) {
  document.body.classList.add('k-host');
  if (!document.body.matches('.category-キノコ探索日記') &&
      !document.querySelector('.entry-categories .category-キノコ探索日記'))
    document.querySelector('.k-nav [aria-current]')?.removeAttribute('aria-current');
}
''' +js+'</script>\n<!-- C43 END -->')


if __name__ == '__main__':
    print(candidate(Path(sys.argv[1])))
