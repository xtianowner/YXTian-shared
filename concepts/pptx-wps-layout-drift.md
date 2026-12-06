---
title: PPT 在 WPS 里字往下掉、序号偏：原因与修法
type: concept
created: 2026-12-06
updated: 2026-12-06
tags: [method, tool]
sources: [筱天自用实践 2026-12-03 至 12-04, fontTools 读字体 hhea 表 2026-12-04, LibreOffice 对照渲染 2026-12-04]
tested: 实测 2026-12-04
---

# PPT 在 WPS 里字往下掉、序号偏：原因与修法

用代码（python-pptx 之类）生成的课件，在 Keynote 里一切正常，到了 WPS 里却出现：整页文字偏下；长条和小框里的字贴着底边，甚至溢出；圆形序号里的数字歪到一边。我们连续两份课件都踩过。

## 三个原因

1. **行高跟着字体变，WPS 把多出来的高度加在字的上方（主因）。**
   - 多倍行距（100%、150%）是按字体自带的行高算的。实测（fontTools）：苹方 PingFang SC 的行高是字号的 **1.4 倍**（ascent 1060 / descent 340，em 1000）；黑体 Heiti SC 是 **1.03 倍**（860 / 140 / lineGap 30）。
   - WPS、PowerPoint 一类软件把多出来的高度放在每行字的**上面**，字就往下沉。Keynote 的算法不同，所以看不出来。
   - 从黑体换成苹方以后，同样写 100% 行距，每行字都往下沉约 0.37 个字号；字号 10、行距 150% 的小框，字直接掉出框外。
2. **用了对方电脑上没装的字体。** WPS 会自动换成别的字体，宽度和基线都变了，圆里的数字就歪了。
3. **数字是一个文本框叠在圆上。** 文本框顶对齐，加上字体的基线偏移，在 PowerPoint 里会偏。只把数字写进圆里、上下居中还不够，前两条不解决照样偏。

## 修法

- **行距一律写固定磅值**：每段行距 = 字号 × 原倍数 × 1.03（XML 里是 `a:lnSpc/a:spcPts`，单位是百分之一磅）。固定磅值和字体无关，用哪个软件打开都一样；乘 1.03 是为了保持按黑体调好的版式。
- **圆形序号直接画成图片**：用 PIL 画圆加数字，按 4 倍分辨率画再缩小。任何软件里数字都在正中。
- **长条、标签里的字**：文字框撑满整个容器，上下居中（`anchor=ctr`），上下边距设 0。不要在长条里贴一个矮文本框。
- **只用对方机器上肯定有的字体**：中文用苹方；英文数字用 Mac 自带的 DIN Condensed 这类系统字体。新加字体前先 `fc-list | grep 字体名` 确认。

## 怎么验收

- Keynote 出的图**不算验收**。再用 LibreOffice 出一遍图：它的行距算法和 WPS、PowerPoint 是同一类，字沉底、字掉出长条这些问题都能在它里面复现。
  ```
  soffice -env:UserInstallation=file:///tmp/lo_profile --headless --convert-to pdf 课件.pptx
  pdftoppm -r 100 -png 课件.pdf p
  ```
- **坑**：Mac 上的 LibreOffice 看不到苹方（它在系统的下载字体目录里），也看不到 DIN Condensed、Menlo，中文会整片空白，这样验收就没意义。要把字体文件拷进 `/Applications/LibreOffice.app/Contents/Resources/fonts/truetype/`，拷完用 `pdffonts 课件.pdf` 看用上的是不是 PingFangSC。
- 用 Homebrew 装 LibreOffice 可能因为校验值过期而失败；去官方下载页，核对 `.sha256` 后手动装。

## 以后每次出 PPT

1. 生成脚本里直接按上面的规矩写行距、画序号、选字体，别等出了问题再修。
2. 交付前 Keynote 看一遍，LibreOffice 再看一遍，逐页看字在框里是否居中、有没有溢出、序号正不正。
3. 有人说「在 WPS 里看着不对」，先查这一页。
