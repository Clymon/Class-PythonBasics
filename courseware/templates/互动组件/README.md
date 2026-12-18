# 互动组件（可直接内联进单文件课件）

四个纯前端小组件，无依赖，离线可用。把 `interactive.css` 放进 `<style>`、`interactive.js` 放进 `</body>` 前的 `<script>` 即可。

## 用法

### 1. 下标体验 `ixw`
```html
<div class="ixw" data-ix="中国人"></div>                     <!-- 字符串：按字符切开 -->
<div class="ixw" data-ix="10|20|30" data-name="nums"></div>  <!-- 列表：用 | 分隔 -->
```
点格子显示 `s[i] → 值`；“倒着数”按钮切换负索引。

### 2. 连线 `mxw`
```html
<div class="mxw" data-pairs='[["s[0]","第一个字符"],["s[-1]","最后一个字符"]]'></div>
```
每个条目带一个圆点接线点：**从左侧圆点按下拖到右侧圆点松开**即可连线（拖到条目附近会自动吸附到圆点，线从圆点到圆点）；也可以**点左边出线头、再点右边**连上。连对留绿线并锁定；**连错时线会缩回起点、两端条目闪红并抖动、下方提示“这两个不配对，再试试”**；全部连对提示“全对”。

### 3. 代码单步 `cxw`
```html
<div class="cxw" data-code="nums = [10, 20, 30]
print(nums[0])" data-runs='[[0,"nums = [10, 20, 30]"],[1,"10"]]'></div>
```
`data-runs` 每项 `[行号, 输出]`；“运行一步”高亮该行并追加输出。

### 4. 随机按钮 `rnw`
```html
<div class="rnw" data-range="0,2"></div>
```
每点一次取一个范围内的随机数，右侧留下历史。

## 注意
- 属性里的引号会被 HTML 解码，生成时用 `html.escape(..., quote=True)` 处理，避免 JSON 被单引号截断。
- 组件替代原来的静态图，不额外增加页数。

### 5. 文字变形动画 `tmw`
```html
<div class="tmw" data-mode="replace" data-text="hello itheima and itheimaApp" data-find="itheima" data-to="ITHEIMA"></div>
<div class="tmw" data-mode="upper" data-text="hello world"></div>
```
进入页面先停留约 1.4 秒展示**原样**（提示“看上面的原样，马上开始…”），再逐段/逐字变形；替换模式结束显示“替换了 N 处”，大小写模式显示“全部变大写/小写”。点“播放”可重播。
