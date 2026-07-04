import { fetchApi } from './client';

interface SandboxFile {
  path: string;
  is_dir: boolean;
  name?: string;
}

export const sandboxApi = {
  listFiles: async (path: string = ""): Promise<SandboxFile[]> => {
    return fetchApi<SandboxFile[]>(`/sandbox/files?path=${encodeURIComponent(path)}`);
  },
  readFile: async (path: string): Promise<{ content: string }> => {
    return fetchApi<{ content: string }>(`/sandbox/file?path=${encodeURIComponent(path)}`);
  },
  writeFile: async (path: string, content: string) => {
    return fetchApi(`/sandbox/file?path=${encodeURIComponent(path)}`, {
      method: 'PUT',
      body: JSON.stringify({ content })
    });
  }
};
