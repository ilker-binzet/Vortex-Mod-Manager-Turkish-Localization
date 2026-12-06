# Vortex 2.9.1 çeviri incelemesi

İncelenen sürüm: Vortex 2.9.1, kaynak etiketi `v2.9.1`, commit `c80326367cbe6d96621ad6cf4a5488ef49bac110`. Kurulu uygulamanın İngilizce dosyaları, çeviri eklentisi ve birlikte gelen bazı eklentiler kullanıldı.

- Vortex önce kullanıcı `locales/tr` klasörünü, ardından çeviri eklentisini, son olarak yerleşik çevirileri arar. Kaynak: [i18n.ts](https://github.com/Nexus-Mods/Vortex/blob/v2.9.1/src/renderer/src/util/i18n.ts).
- Çeviriler dosya ve alan adına göre yüklenir. Özellikle iç içe anahtarları İngilizce cümlenin kendisiyle değiştirmek yeterli değildir. [Çeviri anahtarı rehberi](https://github.com/Nexus-Mods/Vortex/blob/v2.9.1/docs/I18N_MIGRATION_GUIDE.md).
- REA ile kurulu `theme-switcher` JavaScript paketi statik incelendi; paketle gelen kaynak haritasındaki `SettingsTheme.tsx` içinde “Appearance”, “Use legacy Vortex UI” ve tema uyumluluğu açıklamaları `t(...)` ile çağrılıyor. Bu anahtarlar Türkçe `common.json` dosyasına eklendi. REA sonucu sınırlı statik analizdir, çalışma zamanı testi değildir.
- Açık Vortex penceresinde yan çubuktaki bazı İngilizce erişilebilir adlar görüldü. Örneğin [Spine.tsx](https://github.com/Nexus-Mods/Vortex/blob/v2.9.1/src/renderer/src/views/components/Spine/Spine.tsx#L75) dosyasında `Home` ve `Games`, [Notifications.tsx](https://github.com/Nexus-Mods/Vortex/blob/v2.9.1/src/renderer/src/views/components/Spine/notifications/Notifications.tsx#L150) içinde `Notifications` doğrudan kodda kullanılır. Bu çağrılar çeviri işlevine bağlanmadığı için JSON'a anahtar eklemek tek başına yeterli değildir.
- Kaynak taraması yalnızca doğrudan çözümlenebilen metinlerin bir bölümünü kapsar. Harici eklentilerin tüm sürümleri, dinamik metinler ve çeviri sistemine bağlanmamış arayüzler ayrıca ele alınmalıdır. Sıfır aday %100 çeviri kanıtı değildir.

Araç topluluk çalışmasıdır. Logo Vortex kaynak deposunda yer alan Nexus Mods görselinden alınmıştır; resmi Nexus Mods yazılımı olduğu iddia edilmez. Windows'un `version.dll` dosyası yalnızca dosya sürümünü okumak için kullanılır, Vortex'e DLL enjekte edilmez.
