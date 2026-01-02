import streamlit as st
import math
from collections import Counter

st.set_page_config(page_title="中文分词（词典 + 互信息）", layout="wide")
st.title("📘 中文自动分词：词典优先，互信息补充")

# ----------------------
# 基础工具
# ----------------------

def is_chinese(c):
    return '\u4e00' <= c <= '\u9fff'

def preprocess(text):
    return [c for c in text if is_chinese(c)]

# ----------------------
# 正向最大匹配分词
# ----------------------

def forward_max_match(chars, dictionary, max_len=6):
    result = []
    i = 0
    while i < len(chars):
        matched = False
        for l in range(min(max_len, len(chars) - i), 0, -1):
            word = ''.join(chars[i:i+l])
            if word in dictionary:
                result.append(word)
                i += l
                matched = True
                break
        if not matched:
            result.append(chars[i])
            i += 1
    return result

# ----------------------
# 互信息计算
# ----------------------

def calc_mi(chars):
    char_freq = Counter(chars)
    bigram_freq = Counter(zip(chars[:-1], chars[1:]))

    mi = {}
    total_chars = len(chars)
    total_bigrams = sum(bigram_freq.values())

    for (a, b), f in bigram_freq.items():
        p_ab = f / total_bigrams
        p_a = char_freq[a] / total_chars
        p_b = char_freq[b] / total_chars
        mi[(a, b)] = math.log2(p_ab / (p_a * p_b))

    return mi

# ----------------------
# 基于互信息的二次合并
# ----------------------

def mi_merge(words, mi, threshold):
    result = []
    i = 0
    while i < len(words):
        if i < len(words) - 1:
            w1 = words[i]
            w2 = words[i + 1]

            # 只在边界处考察最后一字 + 第一字
            a = w1[-1]
            b = w2[0]

            if mi.get((a, b), -999) >= threshold:
                result.append(w1 + w2)
                i += 2
                continue

        result.append(words[i])
        i += 1

    return result

# ----------------------
# 页面 ① 统计语料
# ----------------------

st.header("① 上传统计语料（用于计算互信息）")
corpus_file = st.file_uploader("上传统计语料（txt）", type="txt")

mi = None

if corpus_file:
    corpus_text = corpus_file.read().decode("utf-8")
    corpus_chars = preprocess(corpus_text)
    mi = calc_mi(corpus_chars)
    st.success(f"统计完成：{len(corpus_chars)} 个汉字")

# ----------------------
# 页面 ② 上传词典
# ----------------------

st.header("② 上传词典（正向最大匹配）")
dict_file = st.file_uploader("上传词表文件（txt，每行一个词）", type="txt")

dictionary = set()

if dict_file:
    dict_text = dict_file.read().decode("utf-8")
    for line in dict_text.splitlines():
        word = line.strip()
        if word:
            dictionary.add(word)
    st.success(f"词典加载完成：{len(dictionary)} 个词")

# ----------------------
# 页面 ③ 分词实验
# ----------------------

st.header("③ 分词实验")

test_text = st.text_area("输入 / 粘贴待分词文本")
threshold = st.slider("互信息阈值", -5.0, 10.0, 2.0, 0.1)

if st.button("开始分词"):
    if not (mi and dictionary and test_text):
        st.warning("请先上传统计语料、词典，并输入待分词文本")
    else:
        chars = preprocess(test_text)

        # 第一步：词典分词
        dict_words = forward_max_match(chars, dictionary)

        # 第二步：互信息合并
        final_words = mi_merge(dict_words, mi, threshold)

        st.subheader("📌 分词结果")
        st.write(" / ".join(final_words))
