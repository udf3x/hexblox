import fs =require('fs');
import path =require('path');

import conf from './helpers/Config';

const env = conf.baseUrl.indexOf('localhost') !== -1 ? 'development' : 'production';
console.log('Env =',env);

const scripts: Record<string, string> = {
	// Thumbs
	playerThumbnail: fs.readFileSync(path.join(__dirname, '../scripts/player/thumbnail.lua')).toString(),
	playerHeadshot: fs.readFileSync(path.join(__dirname, '../scripts/player/headshot.lua')).toString(),
	imageTexture: fs.readFileSync(path.join(__dirname, '../scripts/asset/image.lua')).toString(),
	assetThumbnail: fs.readFileSync(path.join(__dirname, '../scripts/asset/asset.lua')).toString(),
	meshThumbnail: fs.readFileSync(path.join(__dirname, '../scripts/asset/mesh.lua')).toString(),
	gameThumbnail: fs.readFileSync(path.join(__dirname, '../scripts/asset/game.lua')).toString(),
	headThumbnail: fs.readFileSync(path.join(__dirname, '../scripts/asset/head.lua')).toString(),
}

// Escape a config value for a double-quoted Lua string. The old .replace('"', '\\"') only handled the
// first quote and no backslashes. Function replacements also stop `$&`/`$'` in a value being expanded.
const luaEsc = (v: string) => v.replace(/\\/g, '\\\\').replace(/"/g, '\\"').replace(/\n/g, '\\n').replace(/\r/g, '\\r');
const baseUrl = luaEsc(conf.baseUrl);
const auth = luaEsc(conf.authorization);

for (const s in scripts) {
	scripts[s] = scripts[s]
		// set base url
		.replace(/local url = "base_url"/g, () => `local url = "${baseUrl}"`)
		// set access key
		.replace(/_AUTHORIZATION_STRING_/g, () => auth)
		.replace(/isDebugServer = false/g, env === 'development' ? 'isDebugServer = true' : 'isDebugServer = false')
		// set upload url
		.replace(/UPLOAD_URL_HERE/g, () => 'http://127.0.0.1:' + conf.port + '/api/upload-thumbnail-v1')
		.replace(/AccessKey/g, () => auth)
		.replace(/local baseURL = "http:\/\/localhost";/g, () => `local baseURL = "${baseUrl}";`)
	    // replace all other http://localhost occurrences cause sometimes it fucks up
		.replace(/http:\/\/localhost/g, () => baseUrl);
}

export default () => {
	return scripts;
}