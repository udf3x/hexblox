import sharp = require("sharp");

// Poor man's anti-aliasing
export const resolutionMultiplier = {
	game: 4,
	asset: 1,
	userThumbnail: 2,
	userHeadshot: 2,
	mesh: 1,
	texture: 1
};

let uploadCallbacks: Record<string, Array<(args: any) => void>> = {};
export const doesCallbackExist = (id: string): boolean => {
  return uploadCallbacks[id] !== undefined;
}

// fuicking hate this it crashes
export const getUploadCallbacks = () => uploadCallbacks;
export const registerCallback = (key: string, callback: (args: any) => void) => {
  if (!uploadCallbacks[key]) {
    uploadCallbacks[key] = [];
  }
  uploadCallbacks[key].push(callback);
  return () => {
    if (uploadCallbacks[key]) {
      uploadCallbacks[key] = uploadCallbacks[key].filter(cb => cb !== callback);
      if (uploadCallbacks[key] && uploadCallbacks[key].length === 0) {
        delete uploadCallbacks[key];
      }
    }
  };
}

export const awaitResult = (key: string): Promise<void> => {
  return new Promise((res) => {
    const timeout = setTimeout(() => {
      console.warn(`timeout waiting for ${key}, skipping`);
      unregister();
      res();
    }, 1 * 60 * 1000);

    const unregister = registerCallback(key, () => {
      clearTimeout(timeout);
      unregister();
      res();
    });
  });
}
export const getResult = (key: string, upscaleAmount: number): Promise<any> => {
  return new Promise((res, rej) => {
    const timeout = setTimeout(() => {
      console.warn(`timeout waiting for key: ${key}, skipping`);
      unregister();
      // Reject so callers get a real error instead of crashing on `undefined.thumbnail`.
      rej(new Error(`Render ${key} timed out`));
    }, 2 * 60 * 1000);

    const unregister = registerCallback(key, async (data) => {
      clearTimeout(timeout);
      unregister();

      try {
        // Work on a copy: several callbacks can receive the same upload object.
        const out = { ...data };
        if (typeof data.thumbnail === 'string') {
          const input = Buffer.from(data.thumbnail, 'base64');
          const originalImage = await sharp(input).metadata();
          if (typeof originalImage.width !== 'number' || typeof originalImage.height !== 'number') {
            throw new Error('bad image dimensions');
          }

          const image = await sharp(input)
            .resize(
              Math.trunc(originalImage.width / upscaleAmount),
              Math.trunc(originalImage.height / upscaleAmount)
            )
            .png({ compressionLevel: 9, quality: 99, effort: 10 })
            .toBuffer();

          out.thumbnail = image.toString('base64');
        }
        res(out);
      } catch (error) {
        console.error("error processing image:", error);
        rej(error);
      }
    });
  });
};
