from bs4 import Comment, NavigableString, Tag

SKIP_TEXT_TAGS = {"style", "script", "noscript", "svg", "title", "head", "math", "template"}


def _local(name):
    if not isinstance(name, str):
        return ""
    return name.rsplit("}", 1)[-1].lower()


def is_text_node(node):
    # Satu-satunya aturan untuk menentukan node teks. Parser dan injector wajib memakai fungsi ini,
    # supaya nomor node di keduanya selalu cocok.
    if not isinstance(node, NavigableString) or isinstance(node, Comment):
        return False
    return not any(_local(parent.name) in SKIP_TEXT_TAGS for parent in node.parents if isinstance(parent, Tag))


def iter_text_nodes(tag):
    return [node for node in tag.descendants if is_text_node(node)]
