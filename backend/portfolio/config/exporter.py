"""Build the downloadable .zip: index.html, styles.css, assets/, README.txt."""
import io
import os
import zipfile

from .renderer import render_site, site_css

README = """{title}
{underline}

This folder is a complete static website. There is no build step and no JavaScript.

Open it locally
  Double-click index.html.

Host it for free
  GitHub Pages: create a repository, upload these files, then in
    Settings > Pages choose "Deploy from a branch" (main, / root).
  Netlify: drag this folder onto https://app.netlify.com/drop

Files
  index.html   the page
  styles.css   colors, fonts and layout (edit the :root block at the top to restyle)
  assets/      your images
"""


def build_zip(portfolio):
    assets = list(portfolio.assets.all())
    names = {a.id: f'assets/{a.id}-{os.path.basename(a.file.name)}' for a in assets}

    html = render_site(portfolio, mode='export', asset_url=lambda a: names[a.id])

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('index.html', html)
        zf.writestr('styles.css', site_css(portfolio.theme))
        for asset in assets:
            try:
                with asset.file.open('rb') as fh:
                    zf.writestr(names[asset.id], fh.read())
            except FileNotFoundError:
                continue  # file removed from disk; the page just shows no image
        zf.writestr('README.txt', README.format(
            title=portfolio.title, underline='=' * len(portfolio.title)
        ))
    buffer.seek(0)
    return buffer
