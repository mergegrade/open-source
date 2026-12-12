// C2's other opinion for TypeScript and JavaScript (C-PREREGISTRATION.md): ESLint 9 with
// eslint-plugin-import-x's `import-x/no-cycle` on a full checkout. Tools are installed outside the
// repository (tools dir with package.json):
//   npm install eslint@9.39.5 eslint-plugin-import-x@4.20.0 typescript-eslint@8.75.0 typescript@5.9.3 eslint-import-resolver-typescript@4.4.6
// The TypeScript resolver is the usual one for TS projects: it also maps "./x.js" to x.ts. It
// reads the checkout's tsconfig, so path aliases resolve there and not in ours (category (b)).
import { createRequire } from "node:module";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const EXTENSIONS = [".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"];

/** The flat config: only the cycle rule, type imports ignored by the rule, dynamic import() ignored,
 *  require() followed (it also follows requires inside functions: category (a) when it disagrees). */
export function cycleConfig(tseslint, importX, resolver) {
  return [
    {
      files: EXTENSIONS.map((e) => `**/*${e}`),
      languageOptions: { parser: tseslint.parser, parserOptions: { ecmaVersion: "latest", sourceType: "module", ecmaFeatures: { jsx: true } } },
      plugins: { "import-x": importX },
      settings: { "import-x/extensions": EXTENSIONS, "import-x/resolver-next": [resolver] },
      rules: { "import-x/no-cycle": ["error", { maxDepth: 8, ignoreExternal: true, commonjs: true, allowUnsafeDynamicCyclicDependency: true }] },
    },
  ];
}

/**
 * {file: {cycle: boolean} | {error: string}} for the given files of a checkout.
 * @param {string} tools
 * @param {string} dir
 * @param {string[]} files
 */
export async function theirsJs(tools, dir, files) {
  const req = createRequire(join(tools, "package.json"));
  const load = async (name) => (await import(pathToFileURL(req.resolve(name)).href)).default ?? (await import(pathToFileURL(req.resolve(name)).href));
  const { ESLint } = await import(pathToFileURL(req.resolve("eslint")).href);
  const tseslint = await load("typescript-eslint");
  const importX = await load("eslint-plugin-import-x");
  const { createTypeScriptImportResolver } = await import(pathToFileURL(req.resolve("eslint-import-resolver-typescript")).href);
  const config = cycleConfig(tseslint, importX, createTypeScriptImportResolver());
  const eslint = new ESLint({ cwd: dir, overrideConfigFile: true, overrideConfig: config, errorOnUnmatchedPattern: false, ignore: false });
  const out = {};
  for (const file of files) {
    try {
      const [result] = await eslint.lintFiles([join(dir, file)]);
      const fatal = result?.messages.find((m) => m.fatal);
      out[file] = fatal ? { error: fatal.message.slice(0, 200) } : { cycle: (result?.messages ?? []).some((m) => m.ruleId === "import-x/no-cycle") };
    } catch (err) {
      out[file] = { error: String(err.message).slice(0, 200) };
    }
  }
  return out;
}
