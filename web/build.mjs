import { mkdir, copyFile, rm } from 'node:fs/promises';
await rm(new URL('./dist/', import.meta.url), { recursive: true, force: true });
await mkdir(new URL('./dist/assets/', import.meta.url), { recursive: true });
await copyFile(new URL('./index.html', import.meta.url), new URL('./dist/index.html', import.meta.url));
await copyFile(new URL('./style.css', import.meta.url), new URL('./dist/assets/style.css', import.meta.url));
