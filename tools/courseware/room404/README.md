# 机房 404

在 Chrome / Edge 中打开 courseware/working/机房404.html。需启用 WebGL，首次打开无需网络。WASD 走位，拖动环视，E 或点击调查，J 查看纸条和机房地图。点击设置可关闭声音、人影与暗灯、录像纹理。

本关有两段环境谜题、两条从八道样题中抽取的客观记录、一道 E49 编程修复、两个结局。刷新保留关卡及代码，回到过道。重新开局替换本地进度。只运行自己理解的代码，编程按输出核验。

## 制作

用 python3 build.py /path/to/three/package 重建。需要解包的 three@0.160.0（MIT），本地 sources/期末自练/，以及含离线 Pyodide 0.27.7 的代码幸存者构建文件。python3 verify.py 使用 Playwright 与 Chrome 验证离线主线。

设计参考 Steam 商店介绍，包括 [The Exit 8](https://store.steampowered.com/app/2653790/) 的环境观察、[夜勤事件](https://store.steampowered.com/app/1228520/) 的夜班气氛与可选录像效果、[The Looker](https://store.steampowered.com/app/1985690/) 的解谜喜剧。场景、几何、贴图、剧情与音效为本项目实现。
