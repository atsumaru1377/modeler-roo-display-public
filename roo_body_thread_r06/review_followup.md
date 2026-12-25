# 独立レビュー1周目への追加検査（部分結果・未承認）

形状と既存テストは変更していない。追加テスト `tests/test_review_gaps.py` はRedのまま。T3/T4/T5は未達であり、以下の有限標本を安全上限や全連続経路の証明として扱わない。

## T3 実STLの対向面測定

`source/review_verify.py` をBlender 5.2で実行し、`review_walls_partial.json` と部品別 `review_wall_02/03/04/06/07/foot_cutout.json` を再生成する。02/03/04/06/07は軸0.2 mm刻み・64方位の半径rayで、同一線上の内外対向三角形との材料区間を測る。値は順に58.70、14.55、3.20、3.05、32.95 mm。位置・方向・検査範囲・標本数は各JSONに記録。脚切欠きは04の穴壁 r40～110、z1～7 と外周壁 r111.8～112.2 を全6区画から分類し、三角形の頂点・辺・面の最短点対を求めた。線分の両端から0.001 mm内側を結ぶBVH rayに他面交差がなく、中点が材料内にある標本値は5.75802 mm。分類は共有縁を持たない穴壁と外周壁に限定した。切欠きの他の対向面や半径rayの標本間により薄い箇所がないとの証明ではない。

03の座面溝は担当者判断待ち。半径rayによる0.0527 mmは隣接境界の誤検出として破棄した。面分類による三角形対距離も、外面集合が空、修正後は共有縁ゼロ距離で失敗した。空集合や曖昧な分類のまま結果を埋めない。T3全体はRed。

## T5 実メッシュの固定位相プローブ

`source/review_motion.py` の `review_motion_partial.json` に、04→06、06→04、04→07、03→02を別々に記録した。軸方向は全対で肩隙間0.29 mmに交差三角形0、0.31 mmでそれぞれ4887/4681/5355/3175。横方向24方位の0.29 mmでも交差三角形があり、BVHの面接触を体積侵入と同一視できない。`source/review_motion_volume.py` は同じ全4対を固定位相のManifold交差体積で、軸0.01/0.29/0.31/0.50 mm、横0.10/0.20/0.29/0.31 mm×24方位、傾き0.01/0.05/0.10/0.30/0.50度×24方位で照合する。記録は `review_motion_volume_partial.json`。肩全面着座なら理想剛体の傾きは0だが、片当たりでは肩・案内・ねじ面の連成を考慮する必要がある。H=220 mmの遠端幾何移動は傾きθに対してH sinθであり、0.5度なら1.91984 mm、二段分H=440 mmなら3.83968 mmとなるが、この姿勢が許されるという意味ではない。全状態の安全側数値上限は未確定。自由回転でのねじ戻しは固定位相がたとは別動作。T5はRed。

交差体積は全対で軸0.29 mmが0、0.31 mmでは順に1.160302/1.160061/1.160302/1.431759 mm³。横0.29 mmの24方位最大は0.000739/0.000748/0.000739/0.000094 mm³で、数値許容0.001 mm³より小さいが厳密な0ではない。肩隙間0.01 mmで傾き0.01度の24方位最大はT36の3対が0、T80が6.819724 mm³。各角度の姿勢を全面着座・片当たりの連続可能集合へ対応付けていないため、これらの離散値から許容がたや遠端変位の上限は出せない。

## T4 組立経路と回転

`source/review_volume.py` が固定台・支柱と回転台を1度刻み360姿勢で検査し、交差体積最大0 mm³だった。`source/review_nonthread.py` は脚の既定折れ線経路188点（最大0.25 mm刻み）、座面の上からの挿入73点（0.25 mm）、支柱を後から締める順の案内降下161点（0.25 mm）、リングと座面72角度（5度）を調べ、いずれも交差体積0 mm³。棚・リング・座面を一体で回した標準二段の各段と増設三段の各段は各72角度で周辺の脚・軸・支柱・キャップと交差体積0 mm³。結果は `review_nonthread_partial.json`。支柱を棚より先に置くと案内降下で干渉するので、組立順を条件にした。これらは有限標本であり、角度間・位置間の連続範囲は未証明。02下面と01上面の保持隙間0.2 mmは寸法連鎖の値で、動的な抜け止めは未確定。T4はRed。

## 混用の両向き確認

`source/review_pairs.py` と `review_pairs_partial.json`。本体雄04/06→r01 T36雌は、受け5.2 mmを越えた雄ねじ山と貫通穴側で交差三角形2235/2157が出る。雌は貫通であり「先端が底付きする」は誤り。逆向きのr01 T36雄→r06本体雌04/06/07は肩隙間0.01 mmの姿勢とねじ込み24姿勢で交差0。T80のr06雄→r01雌、r01雄→r06雌も同じ調査で交差0。交差0は実印刷での互換・保持力・摩耗を保証しない。r05のT36/T80は両向きの肩直前で交差三角形3299/3012、2818/4252があり混用不可。

## 未完と公開

公開候補の全履歴・枝・タグ・作者・素材・ZIP・全ファイル/画像メタデータは `source/review_publication.py` で追加ファイルの明示指定後に再走査する。公開候補の未追跡 `__pycache__` は削除・追跡しない。独立再レビュー、push、匿名取得、実スライス・実印刷は行っていない。追加検査は `review_checks_r06.json` の全条件を満たしていないため、T3/T4/T5をGreenに変更しない。

## 再実行

リポジトリのルートでBlender 5.2を実行する。`review_verify.py` と `review_pairs.py`/`review_motion.py` は既存の実STLを読む。`review_nonthread.py`/`review_motion_volume.py`/`review_volume.py` は生成原本から別の `/tmp` 出力に固体を再構成する。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python roo_body_thread_r06/source/review_verify.py -- --root roo_body_thread_r06
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python roo_body_thread_r06/source/review_pairs.py -- --root roo_body_thread_r06 --trial roo_thread_fit_r01 --out roo_body_thread_r06/review_pairs_partial.json
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python roo_body_thread_r06/source/review_motion.py -- --root roo_body_thread_r06 --out roo_body_thread_r06/review_motion_partial.json
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python roo_body_thread_r06/source/review_nonthread.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python roo_body_thread_r06/source/review_motion_volume.py
python3 roo_body_thread_r06/source/review_publication.py --repo . --out .agent/publication_audit_result.json
```
