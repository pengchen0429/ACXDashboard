# frontend

## Django 页面

- `src/views/<业务名>/`：按业务放页面组件和挂载入口；例如 `src/views/dyecontrol/Dyecontrol.vue` 与同目录的 `main.ts`。本页专用的子组件、模拟数据和图表逻辑可在文件变大后拆到该目录。
- `src/components/`、`src/api/`、`src/stores/`：分别放跨页面复用的组件、接口和状态；只在一个页面使用的代码留在业务目录。
- 新迁移的页面继续由 Django 管理 URL、权限和导航，使用继承 `base.html` 的轻量模板挂载 Vue。当前不需要引入 Vue Router。
- 在本目录运行 `npm run build:dyecontrol`，将产物生成到 `../static/vue/dyecontrol/`。修改 Vue 源码后重新构建并刷新 Django 页面；生产环境构建后再运行 `collectstatic`。不要手动修改产物。

## Recommended IDE Setup

[VS Code](https://code.visualstudio.com/) + [Vue (Official)](https://marketplace.visualstudio.com/items?itemName=Vue.volar) (and disable Vetur).

## Recommended Browser Setup

- Chromium-based browsers (Chrome, Edge, Brave, etc.):
  - [Vue.js devtools](https://chromewebstore.google.com/detail/vuejs-devtools/nhdogjmejiglipccpnnnanhbledajbpd)
  - [Turn on Custom Object Formatter in Chrome DevTools](http://bit.ly/object-formatters)
- Firefox:
  - [Vue.js devtools](https://addons.mozilla.org/en-US/firefox/addon/vue-js-devtools/)
  - [Turn on Custom Object Formatter in Firefox DevTools](https://fxdx.dev/firefox-devtools-custom-object-formatters/)

## Type Support for `.vue` Imports in TS

TypeScript cannot handle type information for `.vue` imports by default, so we replace the `tsc` CLI with `vue-tsc` for type checking. In editors, we need [Volar](https://marketplace.visualstudio.com/items?itemName=Vue.volar) to make the TypeScript language service aware of `.vue` types.

## Customize configuration

See [Vite Configuration Reference](https://vite.dev/config/).

## Project Setup

```sh
npm install
```

### Compile and Hot-Reload for Development

```sh
npm run dev
```

### Type-Check, Compile and Minify for Production

```sh
npm run build
```

### Lint with [ESLint](https://eslint.org/)

```sh
npm run lint
```
