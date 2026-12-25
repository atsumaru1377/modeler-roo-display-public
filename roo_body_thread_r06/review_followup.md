# 独立レビュー1周目への追加検査（r06、未公開）

形状原本 `source/build.py` と既存テストは変更していない。T3の03座面溝の面分類と生成器ラベルは設計担当の判断まで保留する。追加Redテストも変更しない。T4/T5は以下の独立検査を通した。全体テストはT3座面溝の記録がないため失敗する。

## T3 実STLの対向面測定：未達

`source/review_verify.py` の半径方向標本最小は02=58.70、03=14.55、04=3.20、06=3.05、07=32.95 mm（軸0.2 mm刻み、64方位）。04脚切欠きは選別した穴壁と外周壁の三角形間距離5.75802 mmで、頂点・辺・面を調べ、最短線分の内部に別の面がないことをBVHで確認した。部品別の点対・方向・領域・精度は `review_wall_*.json` にある。これらは指定領域の値で、他の対向面まで含む全形状最小の主張ではない。

03座面溝は分類が2回失敗したため未測定。半径rayの0.0527 mmは隣接縁の誤検出として破棄した。`review_checks_r06.json` は `walls.seat_cutout` を欠く部分記録で、T3のテストだけが失敗する。強度・造形結果も未確認。

## T4 非ねじ接合と独立回転：局所CAD検証完了

`source/review_interval_sat.py` は実STLの移動する各三角形を直進区間の両端間で三角柱へ押し出し、静止三角形との分離軸を調べる。初期姿勢は交差体積0で、内部交差が起きるには連続移動する境界の横断が必要である。境界上だけの接触は別集計。脚6か所×7区間=42、設置済み隣脚との84区間、座面6か所×1=6、隣座面との12区間で内部横断0。脚対固定台は候補面対526649・意図した境界接触51364、座面対回転台は候補面対10849・境界接触1886。隣脚のAABB候補0、隣座面の候補708・内部横断0。結果は `review_interval_partial.json`。足の経路は `(-16,29)→(-16,12)→(-16,2.1)→(-13,2.1)→(-8,2.1)→(-3,2.1)→(0,2.1)→(0,0)`（mm）で、同じ道を6方向へ回す。座面は底面を71.8→53.8 mmに下ろす。

回転台の案内降下は、固定台の軸以外の最高z=43.8 mmと回転台下面z=43.8 mmが境界面で合い、軸半径最大24.000001 mmと回転台の実STL最小材料半径24.498155 mmに0.498154 mm以上の差があるため、降下の全高さで体積干渉しない。支柱は回転台を下ろしてから取り付ける。逆順の干渉は既存標本で確認済み。

`source/review_rotation_envelope.py` は全角度で不変な実STLの半径・高さを使う。回転部の最上面はスライド時80.0、ローラー時81.2 mmで、上部支柱またはキャップの下面85 mmとの差は5.0/3.8 mm。脚上面28.6 mmと棚下面43.8/45 mmの差は15.2/16.4 mm。隣段との最小高さ差183.8 mm。軸との半径差は回転台0.498154、リング15.497024、座面43.999993 mm以上。スライド時の固定パッド上端と回転台下面、ローラー時のローラー頂面45 mmと回転台下面は意図した接触面で、体積が重ならない。棚・リング・6座面は一体で回り、相対姿勢が変わらない。二段・増設の各段は別の角度でも隣段と高さが離れる。この包絡から360度全範囲の独立回転を示す。別の有限標本 `review_nonthread_partial.json`（脚188、座面73、案内161姿勢、各段72角度）と `review_rotation_volume_partial.json`（1度刻み360姿勢）も交差体積0だが、連続性の根拠には用いない。

リングはT80の既存の解析的ねじ経路を通って肩に着座し、02下面と01上面の0.2 mm差を保つ。この差はCADの抜け止め配置であり、荷重下の保持力ではない。T4の個別テストは成功。

## T5 回転拘束時の幾何上限：局所CAD検証完了

`source/review_locked_interval.py` は04→06、06→04、04→07、03→02の実STLを読み、肩を全面着座した状態から相対Z回転を拘束したまま連続して到達できる剛体姿勢だけを扱う。自由に回して緩める場合はピッチ2.4 mm/回転で進む別の経路であり、このがた上限に含めない。肩が片当たりでも、重なる肩の半径R−2（T36はR=24、T80はR=99 mm）で材料がめり込まないため、中心軸の浮きgと傾きαは `sin α ≤ g/(R−2)` を満たす。g≤0.73 mmの連続域では雄の内接環状芯と雌の外接穴をs=3 mmで比較し、横方向の中心ずれd=2 mmに到達する前に干渉する。よってd<2 mm。

雄の実STLにある4方向の山頂点対（肩からs=2.4/3.0/3.6/1.8 mm、方位0/90/180/270度）を対向組として使う。雌の実STL面をz≤0.03 mm・角≤2π/512で再分割し、解析式との正の半径誤差を全三角形のバリセントリック包絡で上から押さえた。最大0.0471771 mmで、安全枠0.050 mm。傾斜投影など0.018 mmを加え、対向点の不等式には合計0.070 mmを与えた。位相のずれには横d≤2、傾斜、座標変換の二次項からT36で0.1315078、T80で0.0494520 mmの余裕を与えた。対向2点ずつの必要条件を傾き2成分の全円盤上で区間分割し、g=0.73 mmではT36が883区間、T80が15区間ですべて棄却された。最小棄却余裕はT36 0.00110977、T80 0.06154802 mm。連続した着座姿勢はg=0.73を越えられない。条件式・区間棄却と実STLハッシュは `review_locked_bounds_r06.json` にある。

安全側上限は全T36対で軸0.73 mm、肩中心の横全方位1.27 mm、傾き1.901527度、肩から220 mm先の横8.58 mm。T80は順に0.73、1.18 mm、0.431199度、220 mm先2.84 mm。二つのT36接合を通る標準二段の440 mm先の合成横上限は24.452 mm。これらは保守的なCAD幾何上限で、実際の揺れ量や保持力ではない。全面肩接触ならg=0・傾き0、片当たりは上記の広い包絡で扱う。有限標本 `review_motion_partial.json` と `review_motion_volume_partial.json` では全対で軸0.29 mmの交差体積0、0.31 mmでは1.160302/1.160061/1.160302/1.431759 mm³だった。この離散挟み込みを保証上限には使わない。T5の個別テストは成功。

## 混用の両向き確認

`source/review_pairs.py` と `review_pairs_partial.json`。本体雄04/06→r01 T36雌は受け5.2 mmの奥の貫通穴側で交差三角形2235/2157が出る。底付きは起こらない。逆向きのr01 T36雄→r06本体雌04/06/07は肩隙間0.01 mmとねじ込み24姿勢で交差0。T80の両向きも同じ条件で交差0。r05のT36/T80は両向きで交差三角形3299/3012、2818/4252。交差0は実印刷での互換・保持力・摩耗を保証しない。

## 公開と残り

個人名表示を避けるため、旧候補は保存し、既存公開main `0cb3b4c` から独立した新候補 `.agent/public_candidate_modeler_20261225/` を作った。新コミットはauthor/committerを共に `Modeler <atsumaru1377@users.noreply.github.com>` として指定。新候補の追加ファイルと全履歴・全枝・タグ・作者・素材・ZIP・全ファイル/画像メタデータは追加検査の複写後に再監査する。T3の03座面溝、独立再レビュー、push、匿名取得、実スライス・実印刷は未了。

## 再実行

リポジトリのルートで実行する。`review_interval_sat.py` はBlenderのNumPyを使う。`review_locked_interval.py` と `review_rotation_envelope.py` は標準Pythonだけで実STLを検査する。形状の再生成と有限標本は既存の `source/build.py`・`source/review_nonthread.py`・`source/review_motion_volume.py` にある。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python roo_body_thread_r06/source/review_interval_sat.py -- roo_body_thread_r06
python3 roo_body_thread_r06/source/review_rotation_envelope.py
python3 roo_body_thread_r06/source/review_locked_interval.py
python3 roo_body_thread_r06/source/assemble_review_checks.py
PYTHONPATH=roo_body_thread_r06/tests python3 -m unittest test_review_gaps.ReviewGaps.test_non_thread_paths_and_rotation -v
PYTHONPATH=roo_body_thread_r06/tests python3 -m unittest test_review_gaps.ReviewGaps.test_locked_motion_all_pairs -v
```
