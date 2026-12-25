_STYLE = """
body{font-family:sans-serif;background:#111;color:#eee;margin:32px;font-size:22px;line-height:1.6;padding-bottom:140px;}
h1,h2{font-weight:600;}
section{margin:36px 0;}
ul{list-style:none;padding:0;}
li{margin:16px 0;}
label{display:block;cursor:pointer;}
details{margin:8px 0 8px 24px;}
.bar{position:fixed;bottom:0;left:0;right:0;background:#111;padding:16px 32px;}
button{font-size:22px;padding:8px 24px;}
a{color:#eee;}
"""


class RenderPageHtml:
    def call(self, *, body: str) -> str:
        return (
            "<!DOCTYPE html>\n<html>\n<head>\n"
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            "<title>Video mash-up</title>\n"
            f"<style>{_STYLE}</style>\n</head>\n<body>\n"
            "<h1>Mash-up</h1>\n"
            f"{body}\n"
            "</body>\n</html>\n"
        )
