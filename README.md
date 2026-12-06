# Vortex Mod Manager Türkçe Çeviri

[Vortex Türkçe çeviri sayfası](https://www.nexusmods.com/site/mods/811)

## Vortex ile kurulum

Nexus Mods sayfasından **Mod Manager Download** seçeneğiyle çeviri paketini indirin. Vortex içinde eklentinin kurulumunu tamamlayın, gerekirse Vortex'i yeniden başlatın ve **Settings > Interface > Language** bölümünden Türkçeyi seçin. Çeviri paketi bir Vortex çeviri eklentisidir; Vortex'in kurulu olduğu klasöre dosya kopyalanması gerekmez.

Paket arşivinin kökünde `tr` klasörü, onun içinde JSON dosyaları bulunmalıdır. Vortex'in eklenti yükleme davranışı sürüme göre değişebilir. Bu depodaki güncellemeler ancak yeni bir paket yayımlandığında Nexus indirmesine yansır.

## Elle kurulum

Vortex 2.12.0 için hazırlanan pakette mod tablosu, mod özellikleri ve elle kurulum ekranının çevirileri `tr/mod_management.json` içindedir. Paketteki `index.cjs`, araç çubuğu, kategori penceresi ve çakışma yardımında Vortex’in sözlükten okumadığı etiketleri Türkçe gösterir. Elle kurulumda tüm özellikler için ZIP dosyasını Vortex’in Eklentiler sayfasındaki kurulum alanına bırakıp uygulamayı yeniden başlatın. Aşağıdaki klasöre kopyalama yöntemi yalnızca sözlükleri yükler.

Vortex'i kapatın. `tr` klasörünü `%APPDATA%\Vortex\locales\tr` konumuna kopyalayın. Vortex'i yeniden açıp dil ayarından Türkçeyi seçin. Depodaki `Interaktif Kurulum.bat` da bu konuma kopyalar.

**Önemli:** Bu konumdaki `tr` klasörü, Vortex ile yüklenen çeviri eklentisinden öncelikli olarak okunur. Bu nedenle eski bir manuel kurulum, daha yeni eklenti çevirisini gizleyebilir. Eklenti paketini kullanmak için Vortex kapalıyken bu klasörü silmek yerine örneğin `tr-yedek` olarak yeniden adlandırabilir, ardından Vortex'i açabilirsiniz. Kendi düzenlemelerinizi önce yedekleyin.

## Çevirinin bakımı

Vortex 2.9.1'de bazı metinler doğrudan İngilizce cümle, bazıları ise belirli bir dosyadaki iç içe anahtar üzerinden bulunur. Örneğin Sağlık Kontrolü'nün yeni anahtarları `tr/health_check.json` dosyasındadır. `{{count}}` gibi değişkenleri ve `<modLink>...</modLink>` gibi etiketleri koruyun.

Kurulu Vortex'in İngilizce JSON dosyalarıyla karşılaştırmak için Python kuruluysa:

```powershell
python tools/ceviri-denetle.py "C:\Program Files\Vortex\resources\locales\en"
```

Bu denetim sadece İngilizce JSON dosyalarındaki anahtarları ve bu kaynaklardaki değişken/etiketlerin korunmasını kontrol eder. Uygulamanın kaynak kodunda, oyun desteği eklentilerinde veya çalışma sırasında oluşturulan metinlerde başka eksikler bulunabilir; sıfır sonuç tüm arayüzün tamamlandığı anlamına gelmez.

Destek ve geri bildirim için Nexus Mods sayfasındaki yorumlar bölümünü kullanabilirsiniz.

### Grafiksel denetim aracı

Windows'ta `Ceviri Denetimi.bat` dosyasını açın. Python 3 ve Tkinter gereklidir. Araç Türkçe ve İngilizce klasörlerini kontrol eder; isteğe bağlı olarak Vortex kaynak kodu klasörü de seçilebilir. Bulguları türüne göre filtreleyebilir, arayabilir ve CSV olarak kaydedebilirsiniz. “Kaynakta ara” İngilizce metnin kaynak kodundaki satırlarını listeler; uygun bir Vortex GitHub klonunda “GitHub’da aç” düğmesi ilgili satıra gider. Otomatik bulma, Vortex ve çeviri klasörlerini yaygın konumlarda arar.

Kaynak taraması yalnızca doğrudan yazılmış basit `t(...)` ve `translate(...)` çağrılarından aday çıkarır. Bir adayın doğru dosya ve bağlamı ayrıca kontrol edilmelidir. Değişkenlerle oluşturulan metinler, birleştirilmiş ifadeler, doğrudan arayüze yazılmış İngilizce ve tüm harici eklentiler bu taramanın dışında kalabilir. Özel adlar ve yüzde işaretleri gibi metinler bilerek aynı bırakılabilir. Bu nedenle bulgular sıfır olsa bile tüm arayüzün %100 çevrildiği sonucuna varılamaz.


### Yedekleme ve ayarlar

“Yedek al”, seçili Türkçe klasöründeki JSON dosyalarını bütünlük bilgileriyle birlikte bir ZIP dosyasına kaydeder. “Yedeği geri yükle”, yalnızca bu araçla oluşturulmuş ve bütünlüğü doğrulanan yedekleri kabul eder; değiştirmeden önce mevcut JSON dosyalarını ayrıca yedekler. Yedekte bulunmayan dosyalar silinmez. Kurulu Vortex klasörüne geri yükleme için Vortex kapalı olmalıdır.

Ayarlar penceresinde yedek klasörünü değiştirebilir ve aracın klasör ayarlarını varsayılanlara döndürebilirsiniz. Bu sıfırlama çeviri dosyalarını değiştirmez. Windows’ta otomatik bulma sırasında Vortex sürümünü okumak için sistemin `version.dll` dosyası kullanılır. Vortex işlemine DLL eklenmez.

Araç, Vortex ile gelen kaynak haritalarındaki bazı eklenti metinlerini de inceler. Doğrudan kod içine yazılmış, çeviri işlevine bağlanmamış metinlerin JSON ile çevrilmesi mümkün olmayabilir. Kaynak: [Vortex 2.9.1 çeviri yükleme kodu](https://github.com/Nexus-Mods/Vortex/blob/v2.9.1/src/renderer/src/util/i18n.ts). Arayüzdeki Nexus Mods görseli, [Vortex kaynak deposundaki logo](https://github.com/Nexus-Mods/Vortex/blob/v2.9.1/src/renderer/src/extensions/nexus_integration/util/nexusmodslogo.ts) kullanılarak gösterilir. Bu araç bir topluluk çalışmasıdır.
