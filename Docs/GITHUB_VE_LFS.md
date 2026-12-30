# Depo düzeni ve Git LFS kararı

- Depoda kaynak kod, ham varlıklar ve belgeler durur. Toplam ham varlık yaklaşık 173 MB; en büyük dosya 6,2 MB
  (ana karakterin GLB modeli).
- **LFS kullanılmıyor**, çünkü tek tek dosyalar küçük ve seyrek değişiyor; ücretsiz LFS kotası her indirmede tükenir.
- `.uasset` dosyaları git'e girmez; ham varlıklardan her derlemede yeniden üretilir ve sürüm sayfasındaki proje ZIP'ine
  konur. Elle düzenlenmiş `.uasset` eklenirse `.gitattributes` onları LFS'e yönlendirir (`git lfs install` gerekir).
- Hatalar ve eksikler GitHub **Issues** altında izlenir.
- Anahtar, parola, imza dosyası depoya konmaz; gerekirse yalnızca GitHub Secrets'a girer.
