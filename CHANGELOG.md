# Changelog

## [4.1.0](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/4.0.4...4.1.0) (2026-12-20)


### Features

* draw icons from other icon sets in drawcustom ([8ff69b5](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/8ff69b5e6b70e42acc41d7ecdc698d506e2dd36c)), closes [#157](https://github.com/OpenEPaperLink/Home_Assistant_Integration/issues/157)

## [4.0.4](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/4.0.3...4.0.4) (2026-12-14)


### Bug Fixes

* require odl-renderer 0.5.18 so icons are drawn without anti-aliasing ([c630c3b](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/c630c3ba4a5b9eb8b7def3fa465f58220d3e138b))

## [4.0.3](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/4.0.2...4.0.3) (2026-12-13)


### Bug Fixes

* do not offer the Telink ATC firmware to Realtek tags ([e5a543a](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/e5a543a2de6e40a010501f1c28d7c03957e528f1)), closes [#388](https://github.com/OpenEPaperLink/Home_Assistant_Integration/issues/388)

## [4.0.2](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/4.0.1...4.0.2) (2026-12-12)


### Bug Fixes

* bump py-atc-ble-oepl to 1.1.2 for RTL firmware setup fix ([63ea409](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/63ea4095c6682d332266bf8d282d1c14ee40689c))
* keep ignored tags selectable in the options ([e15aa0e](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/e15aa0e23af443997acf63903b540a2baf441d97)), closes [#334](https://github.com/OpenEPaperLink/Home_Assistant_Integration/issues/334)

## [4.0.1](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/4.0.0...4.0.1) (2026-12-12)


### Bug Fixes

* keep the tag's refresh type when drawcustom does not set one ([3f049bd](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/3f049bd90b9a7b1d89b87bed623ddaaa752cec63)), closes [#326](https://github.com/OpenEPaperLink/Home_Assistant_Integration/issues/326)

## [4.0.0](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/3.0.0...4.0.0) (2026-12-10)


### ⚠ BREAKING CHANGES

* Home Assistant 2026.11 or newer is required.
* the runtime, boot_count, checkin_count and block_requests sensors are removed. Use the AP-reported update count instead.

### Features

* ATC tags over Bluetooth, following the opendisplay pattern ([681a651](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/681a65134a9986e099af4b1b9cdf8c64e4de3d89))
* bring back diagnostics ([7634feb](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/7634febc0f86dfd829be604fe78c48f4787c00eb))
* credit each tag to the company that made it ([2e75374](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/2e753746d7a94c0e65cc8f4d4d2bae51ce60beda))
* deprecate actions that duplicate buttons, fetch missing tag types on demand ([79107ed](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/79107ed2ea531fea5d792cdef1c0022db19db9cd))
* discovery-first config flow and entry setup ([88f0969](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/88f0969ff00fa82be17b9e4a7f9c344e5fbef846))
* dither for the colours a tag's panel really shows, and preview it so ([cc8eb3d](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/cc8eb3dffdb91632c5231349763c1c13761f1a50))
* draw on Bluetooth tags with drawcustom ([6a7a587](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/6a7a58745ec602675978f36021878aba9212a4fc))
* drawcustom and setled over odl-renderer, keeping old calls working ([1a68975](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/1a6897563b709d7f8d99645bc5286c5eae85a948))
* drawcustom returns what it rendered ([e51b14a](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/e51b14a45011a28f5a3f398f2f5c88a15466f362))
* entity base classes and the sensor platform ([820089e](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/820089ec2357412a0e292b38193e0e8b2c82c3ec))
* link the two devices of an ATC tag set up both ways ([52d06fa](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/52d06fa7af5fa4a0abd1e7895e8506e95e43bef7))
* make the Access Point's display a child device of the Access Point ([e80f283](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/e80f2836f8d1b09c8b7fee70b03beba84ecbc67d))
* migrate registries and entry data to the 4.0 identifier scheme ([9ab78e8](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/9ab78e877bdeb5422114d5e9b3afdf5089654172))
* migrate registries and entry data to the 4.0 identifier scheme ([92c3142](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/92c3142b6972c8175501fb5cb9b28f0d96fe3ee6))
* move action names and descriptions into strings.json ([1643b81](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/1643b810d6cdc8167343b90b75bb653fa5aa4b50))
* name the hardware on an ATC tag's device ([9e14081](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/9e14081563ec9426f72811ca56832f15f4dc6f03))
* offer firmware updates for tags ([7ed5f8a](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/7ed5f8affcef2d96f0ce249fd81e89b7cf4cd751))
* offer firmware updates for tags running ATC firmware ([9f75f22](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/9f75f2283b0af9a3af19017244f2e5557f62d668))
* offer firmware updates for the Access Point and its radio ([1aad3f0](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/1aad3f048a3ef250dd2ab8c6d1f80c95aeecac1d))
* option to hide tags that show Access Point content ([4871403](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/48714032274fb2b9cb56370f40be8a54b1f234bf))
* read ATC panel geometry at setup and hold one device per tag ([b6289fd](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/b6289fd42a2c6a8dc16c5b5cd19694fdf6dd00d7))
* rebuild the integration on py-oepl, py-atc-ble-oepl and odl-renderer ([e23b28a](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/e23b28a1cda0b9f071f260f419d1cc0345a1f106))
* remaining entity platforms, with capability gating ([563291b](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/563291b04bdd2410420dc2a23ec1d0002cc990ab))
* require Home Assistant 2026.11, and test with its own test package ([fdb3c74](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/fdb3c745fb90f57c644d5840b8819c9b20ecc04d))
* restore the Access Point settings the rewrite dropped ([c6949ef](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/c6949efe8f163cde5083ead6956d3fabd2c553fb))
* show rendered images, including on dry runs and ATC tags ([3e97860](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/3e978600d1c6753b2888efd6ee28ec35a5eda4bf))
* wake events and redraw after restart for ATC tags ([a1979bf](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/a1979bf9fe0a702a1e77e9bb398d3a2b7bac0af1))


### Bug Fixes

* accept any odl-renderer 0.5.x from 0.5.15 so OpenDisplay can be installed alongside ([b5020aa](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/b5020aaef3ea8e79f7a44935de6ac48c59b2e135))
* adopt a pre-4.0 entry on discovery instead of duplicating it ([2e63e36](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/2e63e36b6ff681a776ac64fdd7320a9a0fdf2b44))
* adopt two Home Assistant deprecations found in the developer blog ([8cbe2dd](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/8cbe2dd929b958a9a9bc020d2fe260b950514806))
* battery percentage is full at 2.6 V, and says where it is wrong ([0cf6ace](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/0cf6ace502bef474ac2aeefea231cb4e9de488ef))
* drop the NUL that ATC tags send at the end of their name ([ec55d15](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/ec55d15200970c8f1d10e36b0b7e08061f14f190))
* for ""Detected that custom integration 'open_epaper_link' sets an… ([f28c217](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/f28c21761365181cfaf203030678f1c29433baf3))
* give battery percentages the ratio unit Home Assistant now expects ([9d1f90f](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/9d1f90f68ecfdff9beedd4c6fd681e59bcd94a62))
* give the Access Point selects their names back ([d830a7e](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/d830a7e45aa529e29cd8f5cfd85a9463dfd798de))
* give the Access Point's display nothing that only a tag has ([802aff4](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/802aff4c5a0eb54250d5473f889bf98fb28472a3))
* give the Access Point's own display no battery or signal readings ([dbe553a](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/dbe553a6606a5a142553d0798e033000226e1c3a))
* keep drawcustom's rotate a client-side transform, as it was before 4.0 ([b19cfb5](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/b19cfb5916d992ef640b185b2ca5d79ded86cc60))
* label tag images as PNG ([e4ab7f4](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/e4ab7f47a016e3a23501fd6cabb70c6b99d63494))
* let a pre-4.0 entry set up after migrating ([657658a](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/657658a82722e1d5bbf553136c47d30236d8c45e))
* let drawcustom read only files Home Assistant allows, fonts included ([29ecc01](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/29ecc011aa4ff14b6b173bd4dfff4b51ff8421aa))
* let entity IDs change in place on update and event entities ([a44838a](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/a44838a1f3dfec8e32ad6cd18b114af06d1c9fc2))
* migrate the ATC image and drop the ATC light ([18e2264](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/18e22645702447b455ccac2246538a7de0c82842))
* name entities for what they are, as Home Assistant 2026.11 shows the device around them ([dd1f0ed](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/dd1f0ed0f6797d781930f980ee1147b720840272))
* name the Access Point after itself rather than its address ([d64bc32](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/d64bc32336c37bb23b901684e946b21e126d7934))
* name the config entry after the Access Point, not its address ([33aa2d7](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/33aa2d7fdeb945ac9659ed5af5877dad3e9a1d6c))
* name the quiet-hours selects so they sort in the right order ([947b3ee](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/947b3eee11f83d288a7d7c43e840d65108469167))
* offer only devices named as the ATC tag they claim to be ([654c6d2](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/654c6d2a4608a4ac3954745ef1d8909eee2447a3))
* re-key the two tag entities that were renamed in 4.0 ([974d9a8](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/974d9a8c4aed39bc01efba4717be5d9fa7c2a63f))
* read the radio's version once it reports in after a reboot ([e129c3d](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/e129c3d3ae956493c0d9e8c94d525d7ddfdc3c8b))
* recategorise entities and stop two of them filling the recorder ([6b8abcf](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/6b8abcff868ab7c0284a0c25150b508633c8acc7))
* remove devices of hidden and blacklisted tags ([0c930dd](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/0c930dd5d94a7fb623880faa5857042d103257db))
* remove selects the Access Point does not support ([a99410e](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/a99410e7a09d53b45ebd4370df6b2d73c606a468))
* restore the missing actions, all three LED groups, and device targeting ([eb37717](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/eb377176a3a22356fab91571bcd80d4d6a70cef6))
* rotation replaces the tag's setting instead of adding to it ([de9c94d](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/de9c94d82b0a52c951995d6b651da7b64f1ad2a0))
* send black on white as black on white to tags that list white first ([f8c951f](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/f8c951f26b61a713218a9d71f1f0c38b2206cdc6))
* show a tag's firmware version and hardware type on its device ([2a27b07](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/2a27b076e04e7fb858c3ffa0f8983e9922c1e0a2))
* show the real latest firmware version on update entities ([fb037f3](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/fb037f35945914d1a02deac572509a9c3c16dc04))
* timestamp tag images only when the picture changes ([9e877e6](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/9e877e6df4453adcb73ca896208db25539e2ddfb))
* type the integration cleanly and gate mypy in CI ([5f8a2ba](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/5f8a2ba051a44855aa8d5e9d065648bc672fb84a))
* upload through the size-checked tag handle, never transpose the canvas ([5ddf090](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/5ddf090f500fe43dd8a7a1c92733253dc79c15ac))
* verify the device when confirming, not when discovering ([c92209f](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/c92209f66eb2bf3ec0ce5af13281c8e06c61d900))


### Performance Improvements

* check for firmware releases once a day ([7702558](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/7702558718a49996665a7ed5e06de1db32b23158))


### Reverts

* drop the drawcustom action response ([4686060](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/468606039ab12f1dcf3dcc4988b324e8a958cf66))

## [3.0.0](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/2.8.0...3.0.0) (2026-03-27)


### ⚠ BREAKING CHANGES

* remove OpenDisplay (OEPL BLE) support

### Features

* remove OpenDisplay (OEPL BLE) support ([96af68a](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/96af68a600d205fdab59a2212e094495414779fe))


### Bug Fixes

* add green and blue to named colors ([00c33fb](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/00c33fba79dfbcfb23b716161e61af485c62d597))

## [2.8.0](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/v2.7.0...2.8.0) (2025-12-22)


### Features

* **config-flow:** add DHCP discovery for AP devices ([c107abb](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/c107abb6cfcd1988a22ea85ec806f15646db1deb))
* **upload:** add refresh_type parameter to support partial refresh ([a72c2bc](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/a72c2bc56c78ee1bcfd1b3616dadf34b46d641b0))
* **upload:** add refresh_type parameter to support partial refresh ([864cc87](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/864cc87f6510b52064d9d7a6a5148379307e1277))


### Bug Fixes

* **ci:** correct include-v-in-tag to boolean value ([46be136](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/46be13604b98ea873a421f3bd657df7a90c106a4))
* properly set name on discovery of BLE devices ([b2148fb](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/b2148fb04e91bcab46885fd0e902ed65c7d21b5d))

## [2.7.0](https://github.com/OpenEPaperLink/Home_Assistant_Integration/compare/2.6.0...v2.7.0) (2025-12-17)


### Features

* **text:** add multiline support to parse_colors with proper anchor handling ([1be0e77](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/1be0e77f49062248dc8bab090a0ccbd46c1cedf9))


### Bug Fixes

* **multiline:** parse percentage coordinates properly ([3a7ceb0](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/3a7ceb0b7977fea64ffc808e1a27e901e860b47d))
* **text:** allow color tags to span multiple lines in text elements ([c894eb0](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/c894eb0d387462a98c74664fb4bf946c8e3f5b25))
* **text:** correct anchor alignment when using parse_colors ([36a346d](https://github.com/OpenEPaperLink/Home_Assistant_Integration/commit/36a346d52756ec1947191f36b940258ab5aea612)), closes [#242](https://github.com/OpenEPaperLink/Home_Assistant_Integration/issues/242)
