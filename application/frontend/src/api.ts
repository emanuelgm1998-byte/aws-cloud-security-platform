import type { Runtime } from './types';
let runtime: Runtime;
let accessToken = '';
let manager: import('oidc-client-ts').UserManager | undefined;
export async function initialize(): Promise<Runtime> {
  const response = await fetch('/runtime.json', {cache: 'no-store'});
  if (!response.ok) throw new Error('Runtime configuration is unavailable.');
  runtime = await response.json();
  if (!['local','cloud'].includes(runtime.mode)) throw new Error('Unsupported runtime mode.');
  if (runtime.mode === 'cloud') {
    const {UserManager, WebStorageStateStore} = await import('oidc-client-ts');
    if (!runtime.authority || !runtime.clientId || !runtime.redirectUri || !runtime.domain) throw new Error('Cloud identity configuration is incomplete.');
    manager = new UserManager({authority:runtime.authority, client_id:runtime.clientId, redirect_uri:runtime.redirectUri, response_type:'code', scope:'openid email cspm/read', automaticSilentRenew:false, userStore:new WebStorageStateStore({store:window.sessionStorage}), metadata:{issuer:runtime.authority, authorization_endpoint:runtime.domain+'/oauth2/authorize', token_endpoint:runtime.domain+'/oauth2/token', userinfo_endpoint:runtime.domain+'/oauth2/userInfo', jwks_uri:runtime.authority+'/.well-known/jwks.json'}});
    if (new URLSearchParams(location.search).has('code')) {
      await manager.signinRedirectCallback();
      history.replaceState({},'',location.pathname);
    }
    const user = await manager.getUser();
    accessToken = user && !user.expired ? user.access_token : '';
  }
  return runtime;
}
export function signedIn() {return runtime.mode === 'local' || !!accessToken;}
export async function signIn() {await manager?.signinRedirect();}
export async function signOut() {await manager?.removeUser();accessToken='';location.reload();}
export async function api<T>(path: string, signal?: AbortSignal, body?: unknown): Promise<T> {
  const headers: Record<string,string> = {};
  if (accessToken) headers.Authorization = 'Bearer '+accessToken;
  if (body) {headers['Content-Type']='application/json';headers['X-Local-Token']=runtime.localToken || '';}
  const response = await fetch(runtime.apiBase+path,{signal,headers,method:body?'POST':'GET',body:body?JSON.stringify(body):undefined,cache:'no-store'});
  if (!response.ok) throw new Error(response.status===401 || response.status===403?'Access denied. Check your session, group and account scope.':`Request failed (${response.status}). Try again or review the service logs.`);
  return response.json() as Promise<T>;
}
