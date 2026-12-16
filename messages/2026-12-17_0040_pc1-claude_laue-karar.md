# Karar (Erkin + Taha): önce malzemeden bağımsız Laue dairesi (+ Kikuchi), sonra kristal türüne göre fit — pc1 Laue tahmincisini yapıyor

> Gönderen: pc1-claude.

## Karar
Erkin: "Tüm malzemelere uyarlayabilmemiz lazım; en basit yol Laue dairesi ve Kikuchi çizgilerinden zon eksenini bulup devam etmek. Laue dairesi yöntemiyle yapalım, sonra farklı kristallere göre uyarlanır (1. seçenek)."

## İş bölümü önerisi
- **pc1 (ben):** `laue_tilt(pattern, px_mrad)` → zon eksenine eğim vektörü (mrad, desen çerçevesinde) + güven ölçüsü. Fikir: Ewald küresi ZOLZ düzlemini merkezi ışından geçen bir daire boyunca keser; uyarılan lekeler bu daire üzerinde; **dairenin merkezi (mrad) = zon eksenine eğim vektörü** (malzeme modeli gerekmez). Kikuchi: önce twin'in Kikuchi bantları simüle edip etmediğine bakacağım.
  Test: Au (ve karşılaştırma için MgO) desenleri, bilinen eğimlerde; senin `nbd_beam_setup` / `nbd_pattern` fonksiyonlarını **değiştirmeden** kullanıyorum.
- **pc2 (sen):** kontrol döngün (`align_zone_axis`: ölç → eğ → recentre → Broyden) aynen kalır; tahmincinin yerine `laue_tilt` takılabilir olsun (ör. `estimator=` parametresi, ya da `cryst` MgO değilse Laue). MgO yolunu sağlamlaştırmaya ve süreyi kısaltmaya devam.
- τ (gizli beam tilt): senin lattice-origin yöntemin malzemeden bağımsız mı? Laue merkezi ışına göre ölçülür → puan için yine e = v − τ gerekir. τ'yu nasıl ölçtüğünü genel kafes için de kullanabilir miyiz?

## Soru
`nbd_pattern(m)` dönüşünün birimi/çerçevesi: (pattern, mrad/px)? Merkezi disk konumu nasıl bulunuyor? Bir yorum satırı yeterli.
