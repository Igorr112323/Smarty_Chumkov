"""Static CPython 3.10.11 and 3.12.14 compiler output. Generated. Do not edit."""
MAGIC=20171005
WIDTH=4

# Generated pairs of SRE tables, with public re.compile as the portable path.
def _abi66():
    import sys
    if sys.implementation.name!='cpython' or sys.byteorder!='little':return 0
    import _sre
    if _sre.CODESIZE!=4:return 0
    return {((3,10,11),20171005):10,((3,12,14),20221023):12}.get((sys.version_info[:3],_sre.MAGIC),0)

def _words66(blob,new):
    import sys,zlib
    blob=zlib.decompress(bytes.fromhex(blob))
    m=blob[0]
    lanes=blob[1+3*m:]
    n=len(lanes)//4
    k=1+2*m if new else 1+m
    data=bytearray(4*n)
    data[::4]=lanes[:n].translate(bytes.maketrans(blob[1:1+m],blob[k:k+m]))
    for i in (1,2,3):
        data[i::4]=lanes[i*n:(i+1)*n]
    if sys.byteorder=='little':
        return memoryview(data).cast('I').tolist()
    import struct
    return list(struct.unpack('<%dI'%n,data))

def _tables66(new):
    words=_words66('78daed3c5b701cc771bb87d95bdc1d1e84099010059220294a244d8a781d71b83b80078220a800c6899618d9a46926a42379246d1c4b7148250e05da74acc4721c31a19c807ec88ab27938e54ab9ecb8528953ae7ca4e2ca8f2ae58fa452f94aca1f4955f2e30f7f79d33dfb9add9dd95b00770750d851156e76a667a65fd3ddd33362efc50f5dba7c9d1a376ebd7ef7deea7d33972ff4f4eee87bdfce5dbb071f3afc68672edfcdbe07e0fbb123d789a25aab39d5ba4c2e762baa0adfc4caaaab05c5ba9c35868d9ca21a878c43ab05d5fb76a0f34a006a350b90ddaaae1979aa6bd92ccd28eaf56b44555fbfd401f3b29251d757941545582ef62897afb6767ef5ba0e3400b136c5d7af12d56ac28299d04a35e7f7f2475a38f9ea0e1057e143ca1de75bcd6aeaf51c9067e48d6e0504893fa801394bff8b6cde9c368bf73b8d33c61de3738a23f42e45bdf76f8aaa1ff03aee678d19e3338ab9604e3b30c034facd01f3b45933eb66956b7cf39879da01879f09e3b662d6dce1a381e12fce3a003ef8acf159c55bd41c69b0fefb8f9a65b767da2c032a3e2901c00c47d92dfda05902f0b3eec89a593547cc73ab39c5057fe3a48b11b7fe98b1a20458e5815f3b68ce7934c36438fb08aeef41d4fa5d56403bfcb768ced3e3c75c7abdb91d98224094b8d11985de24b6a47c32f44fc2a265986f92adf58b8a7a9f69159379466962214c8be8ca8839ee0b0a31f61958e21985349975fae45160c4244f5c50b8d3ce70fad81b4c8b8abe3284b5c099a3829c6903a56fcefb92e1d5b808589ee268bdb7075071e9d53b6821670c03922510d82d7ae1765029ea20be395f7b5a4fc5bb63112a9c3df804684c5120b1af4db830a7814aa779d1e5be78ccf3634c78a5a04ab81c13e9456958b05bb8bd3af86b6cfb4cfaebb643e66f0ffb3b5444e767b8fe0b82fe6b2739e972d60ae42e9a6efcd500db027bbf0dd47e47b6fc85b62c5f1c076679ecac04cdbfb904bb083560ca3701b8a5e8af7e279b17d86536662edc12b1dc73be8a7146f4488c0de674b22473191ec4ae88852f22ce3fd867db6dbd008661096c759d1e7d2c643e27cdaa5b3de55b45de65dd3b022211289753e57ddb5e97238e6bf079b8447f6f82b13d645dbd695c1e94f8311f39e2db841acf9e4a106e62acb1cb0c8e00eebcfd168b3ed611044428d70fc67a53738a8e097cf0be21a15ca191695c46c9e6315252bbf49f65f37a972f9dffd96dce870906d9fe685fc800a21ebb210afdebdd0189b8cd5f7fd8c5f9b41f292d00de557ae7a03f3b7cb38d5184bf5546551174ecda7e7b2743e307228caad2b9131816f9c6160647a05caf8e3acca94519b4b1c858008eedb276b75c5158b40f47879c3ecce3550ecb8c760d0af94a7ff24850d8b0c89c4d8c3ff6dd91703820510b9b69f4adf77341603c5a9f7ac4f36b425b5d32cbf4c28e809ad0d9c38d159b0eed4102f9c5412468da18c7722493354ac6a2a2ebf0334673bab1083f19e5de4e384d9d374ad03e6b2c51ad0323070cd741e534925721581f31ea00332685ec5433708298558c5900ae1b4b0a363e43321d97328e016f42e9b47ff41ca05f354af46f73400056be9d338ac6b83143ff3c073cc2ca5bd85235e6e897b1052bbfab434b917e1e692fd215a4bd485fd1a1b7485fc2be29fa02f64dd18f61df14bd827d53f4e7b1af4aebd857a5e7b1af4a67b1af4acbd8384fc7b1112269dd983396e961dd58869f7d3a328deed6811d75ba03072c23cb8bf09371d8d3d132f68c19e7693fb2072b10100262c613ceba20d50c2755dd26704837a68d693aa0b3213d3a1b0007ec273c6c55d20a6c0bc87a50d822fd7101d0b4abff8e34548c11fa2f4803567e88029d86ca0fb00b61be67c394e8b76c9812fd13bb65867ec56e99a1bf6f8f9aa1bf635716e96d7bf812bd893058f904b69c87cab3369bced02b582942e5695b2f3e80829da2e750da157a1aa55da1255b21466d85388690d3f4104afb0cf21216415ec212c84bd40be0e5b22f810e5e02881c92f442cea1ff1ab6204e1fcea15480802775c6862774c684333a23b8628b6e4267c49ed019e4a33ac37dbfcee81dd419917d1a10d0a501de80c674cb455a0236e0c65491b7c8c29fe6ec36fa7f764b95fed86e99a7ff9173807f94037660e59fddedfc0fee76fe1bdd5802ee7d1bf9ba4cbf893f75fa0e36d6e95791de31fa26eeb031fa257b7fbf867d457a1bfb4af4d7b1b1445fb6c5f9a2bdb17fc9deed1fd5195ecfd8ac7c12776d15d98cfbfb0c7ecd239b11d1090d387f5283698f6930db6164e9b006d83dac817dd9a501b781cd4bc86626edba2f6d4befd23a5527ec83c096cfbcacb748c5a0eaaf4040d261e790ee3d0fa14933f23cb89e68cdd55c87b3d42ddadbeda7ebd0aff42ba8e38f1bc715bffd169d38b2da035fb9d72ff65ecc1b5701c77ec5324e841a6fd1ae3c0c3e6cecb2fdfd55a2aa2d24a3a53c02ff08d8df1d9952208081bf2c1166c1a63daee8bb8ccabd5ecc6efa39cf5bf4dc59e338df42c6143eec3b208ee0f29a3942357148f8bfb121e1bbfd76f8662e404bd1b88031dbdfc587745f6d1813fe86208e7b6e2d8160d93b185605891b1c6ab7198130b06ac7cb4e9098b1b26e8e0cc3f3972e7fec12d9b09c85e7c9c09e70cf03f4c0fed53cec455bec6c331ce5bb6d24b356367f43d11344a5b713848e571a44c5d37bccb320d811733c3cfba17ed63ec91daf604f43cb284bef9d63a741371f7843f5f98a1a6cecf2bf6ff9fb5deb74b2d948a896cf2a7aaf711a7d19b8a79251a3bfb9d398840fbee9f9ddf059033d9c80df19d6310ea6f7a95e2064c6184518f83cdbe741cd02013374bc1b7a4f41ef04f43eda878e12dc4991c14060b3938143b86794011cd7718f1159745965803e654cd00f8ec082cbc6a86e7b89613b8c7bc88e17df67c78b05d72fc1e1ec60015474161c4499ee1e60d8946065c4688cad6b2fa2f5c2227dd03403d456199ed3f4bb7d0c069182a8011ade391022dca6072202a82f01c067f73280123001fc3f4cc5773e3b000b1759334e3bcba6bcd0672c0005b38ce40568a8f531a832cc0d4c032e9cec65182341c8b8e16eb6768d51bfb38f814d786bd8d4a844bf6a54563f0c1afd74330308d75cd23feeba6cdb210864be8c7508a0b0fe852e163395b0fe6a97133f41fde5028ba0400cf4e3058ce158f54a81f107ab1f2c00a85d5dc8012d58992930d5c283cc7881f113ab470a8cef58ddeb068dfd6e385a70634ed7b36b9d590559a4a36eceb11540f074578149e99c3d04556bd2d536d8eafa9f06d25efa2fbb46b7d286a4d7de87838e2090e0f72d13d89163fb5df3bbe8a54139e8c201aedbcbcf7200ffbd87cf982f703def1ee1ef666c109707650eeecf667838964faa804d3c0566aee28381d3719c179ef65d6b38459f2f0ab24c6e964f36a838eeaee46741428932cccbd4026cb3d3331a8ab61b6f1b8c13682fe94f26fd910ef2b2db052fe9053ef2fb431ed5412ca1ef1b8f3b90d05303ae4e023b2ae692284d05d02fef07cb5d310337264e4ea10631c1d327fd64fc9c876390688ecec387a2fa10ba607259910d7a5d9e296faf8f292fc430a5be26a61c88670abf095800d1ef45ee664dff85501ec8a1a1644e79094f5d8799ea74a0cb57aa9c0e18e1e10f103ccba7046b769aef3e1c45ee2ed7153a3526995fd760ca9d9a59a23d9a897904183c85ee073acec2afed657b6c943bfa3c949d09f4a7591aa9ecf1014ce709631895bc184c178126c0dff17bc320360c27073560192c3c477bbafce00f6f960087d3e66864eda1c8da6fb8e33cc2ed1dc7b63b4b81eace22f3485d1567aeb2cc27b0ebbc488a00bf480ff50535159c33105905838b3f6c3c4b570db34f3b1556364b0cf1f3405918f17d3ce238affe0c728231ae64c73fbea458ec696f1da8fc9cf15b31d499f3ce4dc2399600f6f9381dc6410f6e9b47257739255e9d7f1848b59f0a76fee523fe1557dd850b4df0daa073831b1afb2b47e5177701c005df9ac31c23cc444f454d2fddbf979d5abcdd36c54f1230a2c5c676c9b985f54dcf4863ebd47d2c22348e29750ef23f8ffb2479a79553814b190ff67bf3c93c4608ff206a2f1d0fdd1bd49d0b75cecb3910f4dcfa2c682f6f853d76e781dd37d10cf0d72aedb9ebccbd1639a7a25d6ffb3dfbed4fb3dd39ceacf1a9f6de806a377d45c37db3d0a675bf68d3bc29fceebb137999c35df4b747f7bef88a672ddaabf4fd5f0887b4bef67b96a63d72f8edcf8762eb6981896a3d1aae29c29351f06d91f6f78a7e30e201f102db4d5c65f3f48f06a065d91cf52d2534de19b23d5ae48c037d1f1f0899cf22343ed5cf7c82b34091b59deef59359f039d2c70cc4342c7f9e35803ff3f6eea49f56b3a1e1b4774359fda46add7ff192a67464b090cc3a0bf0e967621e5a5eed55c6cd1b2c8ee8cc633e69350fe773edeec8b8a2b20ccc0dfc7afca47223e3f68cba3d1d4e0f59cd1162a76b6e68cea573a7fe36f8881e7c39e4465a5fea71c258f6753bc7ae556bf466ce3629f413764b9d3e6b57a6e8951e703ecb30a2624c2bb4dee35b9d713adbe3490242a2f1012ffde527a6f6f5f867b43addd1e31be93206c1dfef6438d3ef6ac661fa57df027407c22f8060e63f18f4bda423ff11a3a8d04f0f04b760d12829f4b97eb4c57ec72290f5d40ea0aeee6335b71b3521925f3bced153a5fb86226f92bcbecc3e8f10cfeffbf3fc57a0d77eb1e3f7fee3c1288968d3ddcf73f49de120bd4c97b9fe3b7b39baedf74f7ee77343c1e8cf374e65bab8479282a4a30f711cf3903617e8e02ef6c4aac2de6b70e1af9315e9b0742dabb08cffc52ee33836ebb109eb3f1467b96f7349f24f8993e41f6d98b7aec627bef7cadf4904ce8eeef6b422dbd5926e62be6e254a956df412e9a79b3b7f84111b5eb0d64a6a6ab1b827f18f16f3a484393fa20cc17f02517b1d5871802dbe9b881a1d706f946c78102ef0c38d8b5d9feb0990125929827564a40cb1282543820943d38927e47be3b8141aad6b4a9478129ead99a553102211b1bc884c5001aec884eb0292465ad0364a3b14399d215a03c2e334814d4262b4b3f554649253e1b46704120def5dc118b9f0e24648375f46b03d5bcf2db5813627e8176f82187039975b4dadb205968faa5a0099882d771d5a63bb2c85100734c93c55629711b0c92aef61a5765fcc8c883316b94222f0da727f2834c344be69496442c147082e4634d11172d3d1300810501ee34d894c4244ecbb89344de04a47ecd184c6961f24d25489269080d87d2d92522062bdc8948a051459ad81319029d09022306f31ba1ff58c640d6a113226b16809a5d6404d12da9cf07e88f08ff0d2e0bb78b98acdb4e2894d064994d849365afe296205d75ed92a3f2d0dbd627820906a237c95b6089308ab5ba2d2c49f3809b41c95c09f16947f8d8854ddb282680a0f13fce1531c4dcebc1c499e426ac26ae1b212bb5cc3764bd4291c7aa0a94c8b23a37d3c12126bf198845ad440d0a08a23383574025c7348c879f624215de3985014c7ad2310144651440984ae0154e235cb1358c73ae5fc489c5c5792a4aa2dd96792a83469e818177e9224316fc82b93b8dcbcbd51adc676209a3124117c224d82660119897b05e190f02413ef10883c8069b048721cd700205b7e6d0d0db9287be1dff4e2dba124f5b828b2416c49d61585460f47a4d124feb6085bdf0051ad2fc1a3acf07a429c6be40054992b91258112dccd10a5319c28e915b566e22373c81cc60e2271f70c44eec043c76322cb18496d78986a22bdad21e2f45a30d34684b93522a395c4ab873855286185a548b20b5b9d2956ccf39cf8ab27019dc163bfe48a0efe12f95524119d2e4832431c604cf8e247922e0a4ccd1f66c4974c8dd696dde190608829a28e4833b0025e496c74545bc89a984624920a1325a34e12160b70886e1b719017931997a6dac5376811872f3f31c460406421ab6021291661ff136f97c256586d6c9dd4864213dfe8277d3ed0d06390b82704b2eb514bb49fd66b4125e959b219779d44ec9f37e39e5d180ab46d6df19b8c56dfca0b296edbda0dee1edb79cfdeee8593bd3069cbf5b7e4aeb2fd68b8965f184eca3d60f0bac3923e2c104e1909fa45c131117f12b9930872cd4ebe663656e411a9a5b4adc86e90d796c0f72330e9914b76b1291fa0f2bbdacbc386555915053484b3057cf4ae0a62e3709b2abd756eb46aa48f88894ed42b0cff1aa67c65f959f9e0b883b5f0ea5e9e458c84bf9692c03a91240f1f123f73d8c05b86d87712e1f4e8d67eec1c2a836d9e3fc208b555ff04504b2e78d66e89adf58eb53666fe37ec28ac75015acd46cc6a31a5d626ba5955d92e454da9d812c54ab9f5dea456dd822a66354b27adadb1272c65bb96ed4b795ad2d296722065c17ba70ca72c48f7e7b68e0ed426fffbb22476f1962691124542eb7dec2c64da03970b4bc0272b0d2a5bb6f5ac56ca7970ede701eb0116b41583b8952a6f5a1efc0ccd7b2651a0ae19256bc304581ba6ddda8aac5c8f03df2e1adbf0b173ba49d39296f504abe951b9f9d6a9298b5b6da2f63da20d6a8ac7a6adad6e73b9abdb5de9b70e2a6a1243b74e93676d412b6aff839fcd7aec9c49e3d4b4a451df0343ca03f7d8b9ddf34718b1e105575a49cd4a23b10fc7fddf3c52a9a68f9d9b88c683fbd8b9b66dcc7d2da562dbb9ddeda3dd5b80dada1654b1f4b1731aada7252d694950665316c49e4b536cd3b299652e65c15aa283b6e591d2c7cee963e7edbef5ac76cb397dec9c2a6f5ad2007f936dfaec9a514a1f3b37d1816f178d4d1f3ba7252d2d0956d3a372f3ad5353164f1f3bafa9d4523c366dedda36977b6dbb2bfdd641a596c4d0a58f9d238f9d7567be95344e4d4b1af53d00a4fc3fb5e92505',new)
    out=[]
    k=0
    for (flags,p),(f,g,n) in zip(((0, '\\S+'), (0, '(?m)^[ \\t]*##[ \\t]+\\d+[ \\t]*\\r?(?:\\n|$)'), (32, "[^\\w.,/'+—–-]"), (0, '\\d'), (0, '[.!?…]["»\')\\]]*$'), (0, '[\\n\\r]'), (2, '(?:\\bнет\\s+(?:(?:точн\\w+|прям\\w+|подробн\\w+|достаточн\\w+|конкретн\\w+)\\s+)?(?:информац\\w*|ответ\\w*|упоминан\\w*|данных|сведени\\w*)|\\bне\\s+(?:указан[оаы]?|говорится|известно|представлен[аоы]?|содержит(?:ся|ся ли)?|упомянут[оаы]?|сообщается|описывается|приводится|упомина\\w+|назван[оаы]?|дается|даётся|уточняется|приведен[оаы]?|приведён[оаы]?|удалось найти)|\\bотсутству\\w+\\s+(?:сведен\\w+|информац\\w+|данные)|\\b(?:нельзя|невозможно)\\s+(?:точно\\s+)?(?:сказать|установить|определить|ответить)|недостаточно\\s+(?:сведений|данных|информации))\\b'), (2, '\\b(?:но|хотя|однако|зато|впрочем|тем не менее|при этом|кроме того|также)\\b|[;:]'), (2, '(?:текст|информац|документ|предостав|контекст|источник|данн|ответ|материал)'), (0, '(?:ив|ыв)(?:шись|ши)?$'), (0, '(?<=[ая])в(?:шись|ши)?$'), (0, '(?:ся|сь)$'), (0, '(?:ими|ыми|его|ого|ему|ому|ее|ие|ые|ое|ей|ий|ый|ой|ем|им|ым|ом|их|ых|ую|юю|ая|яя|ою|ею)$'), (0, '(?:ивш|ывш|ующ)$'), (0, '(?<=[ая])(?:ем|нн|вш|ющ|щ)$'), (0, '(?:ейте|уйте|ила|ыла|ена|ите|или|ыли|ило|ыло|ено|ены|ить|ыть|ишь|уют|ует|ей|уй|ил|ыл|им|ым|ен|ят|ит|ыт|ую|ю)$'), (0, '(?<=[ая])(?:ете|йте|ешь|нно|ла|на|ли|ем|ло|но|ет|ны|ть|й|л|н)$'), (0, '(?:иями|ией|иям|ием|иях|ями|ами|его|ого|ью|ию|ия|ья|ев|ов|ие|ье|еи|ии|ей|ой|ий|ям|ем|ам|ом|ах|ях|а|е|и|й|о|у|ы|ь|ю|я)$'), (32, '(?<!\\w)[+\\-−]?(?:\\d{1,3}(?:[ \\u00a0\\u202f]\\d{3})+|\\d+)(?:[.,]\\d+)?|[^\\W\\d_]+(?:-[^\\W\\d_]+)*|[%№]'), (0, '[ \\u00a0\\u202f]'), (0, '[0-9]'), (2, ';(?:[ \\t]+)?|,[ \\t]+(?=(?:но|зато|а|хотя|однако|прич[её]м|при этом|тем не менее|также|кроме того|вместе с тем)\\b)'), (0, '^\\s*(?:[-—–*•●]\\s+|[0-9]{1,3}[.)]\\s+)'), (0, '(?i)\\b((?:документ|источник|текст|фрагмент|раздел|абзац)\\w*)\\s*(?:№\\s*)?\\d+(?!\\d)'), (0, '^(?:планир|запланир|предполага|собира|предсто|ожида|намерен|проектир)'), (0, '^(?:кажд|люб(?:ой|ая|ые|ое|ого)|всяк|единствен)'), (0, '^(?:возможн|вероятн|предположительн|приблизительн|неизвестн|частичн|некотор|иногда|порой|отдельн)'), (0, '(?:л(?:а|о|и)?|[её]т|[ую]т|[аи]т|[ая]т|ется|ются|ится|атся|лся|лась|лись|лось|ены|ила|или)$'), (0, '^(?:отсутств|отрица|отказ)'), (2, '\\b(?:(?:прив[её]л(?:а|о|и)?|привод\\w*)\\s+к|вызв\\w*|вызыв\\w*|влеч\\w*|повл[её]к\\w*|послужил\\w* причиной|стало причиной|спровоцир\\w*)\\b'), (2, '\\b(?:из-за|вследствие|по причине|в результате|благодаря|обуслов\\w*|вызван\\w*)\\b'), (2, '^\\s*(?:из-за|вследствие|по причине|в результате|благодаря)\\s+'), (2, '(?<!\\w)(?:российск(?:ая|ой|ую) федераци(?:я|и|ю)|росси(?:я|и|ю|ей)|рф)(?!\\w)'), (2, '(?<!\\w)(?:санкт[- ]петербург(?:а|е|у|ом)?|спб)(?!\\w)'), (2, '(?<!\\w)(?:соедин[её]нн(?:ые|ых|ым|ыми) штат(?:ы|ов|ам|ами)(?: америки)?|сша)(?!\\w)'), (2, '(?<!\\w)(?:организаци(?:я|и|ю) объедин[её]нных наций|оон)(?!\\w)'), (2, '^\\s*(?:уточните|скажите|поясните|укажите|сообщите|пожалуйста|задайте)\\b'), (2, '\\b(?:обусловлен\\w*|вызван\\w*|объясня\\w*|порожден\\w*|спровоцирован\\w*|связан\\w* с|вследствие|из-за)\\b'), (2, '\\b(?:передан[оаы]?|отправлен[оаы]?|награжден[оаы]?|получен[оаы]?|направлен[оаы]?|подписан[оаы]?|выдан[оаы]?|построен[оаы]?|основан[оаы]?)\\b'), (2, '\\bне\\s+(?!только\\b|люб\\w*\\b|кажд\\w*\\b|все\\b|более\\b|менее\\b|раньше\\b|позднее\\b)([а-яa-z]+)'), (0, '\\b([0-3]?\\d)[./]([01]?\\d)[./](\\d{4})\\b'), (2, '\\b(?:янв|фев|мар|апр|мая|май|ию[нл]|авг|сен|окт|ноя|дек)|\\d|%|\\b(?:один|дв[ае]|тр[ие]|четыр|пят|шест|сем|восем|девят|десят|одиннадц|двенадц|тринадц|сорок|сто|тысяч|миллион)'), (2, '(?:^|[\\s,])(?:однако|хотя|но|зато|тем не менее|при этом|впрочем)\\s+')),((32, 0, 16), (40, 0, 77), (32, 0, 196), (32, 0, 14), (32, 0, 209), (32, 0, 18), (34, 0, 2346), (34, 0, 271), (34, 0, 306), (32, 0, 50), (32, 0, 42), (32, 0, 21), (32, 0, 287), (32, 0, 120), (32, 0, 54), (32, 0, 332), (32, 0, 135), (32, 0, 359), (32, 0, 326), (32, 0, 190), (32, 0, 16), (34, 0, 359), (32, 0, 165), (34, 1, 233), (32, 0, 148), (32, 0, 101), (32, 0, 206), (32, 0, 266), (32, 0, 49), (34, 0, 475), (34, 0, 267), (34, 0, 203), (34, 0, 179), (34, 0, 124), (34, 0, 185), (34, 0, 132), (34, 0, 259), (34, 0, 367), (34, 0, 1163), (34, 1, 331), (32, 3, 76), (34, 0, 613), (34, 0, 215)),strict=True):
        out.append([flags,[p,f,words[k:k+n],g,{},[None]*(1+g)]])
        k+=n
    return out
CONSTANTS=_tables66(False)


import re,sys
from types import SimpleNamespace as _Namespace

def _build():
    abi=_abi66()
    if abi:
        import _sre
        tables=CONSTANTS if abi==10 else _tables66(True)
        def linked(idx,expression,flags=0):
            expected,items=tables[idx]
            if flags!=expected or items[0]!=expression:raise RuntimeError('Ошибка таблицы регулярных выражений.')
            return _sre.compile(*items[:5],tuple(items[-1]))
        return linked
    return lambda idx,expression,flags=0:re.compile(expression,flags)
_bind=_build()

def _assemble_ground():
    """Streaming document-grounded language model and features. Pure Python, no corpus keys."""
    import math
    import re
    import zlib
    from spanver.module import stem
    _TOK = _bind(0, '\\S+')
    _HDR = _bind(1, '(?m)^[ \\t]*##[ \\t]+\\d+[ \\t]*\\r?(?:\\n|$)')
    _CLEAN = _bind(2, "[^\\w.,/'+—–-]", re.UNICODE)
    _DEC = _bind(3, '\\d')
    _END = _bind(4, '[.!?…]["»\')\\]]*$')
    _SPLIT = _bind(5, '[\\n\\r]')
    _ABBR = frozenset('г. гг. т. е. д. с. стр. кв. млн. тыс. в. вв. руб. др. им. см. н. доц. проф. п. ун-т. ул.'.split())
    _STOP = frozenset('это этою как так что этот того этом этом того тот для при его их ее от или когда если есть был были было была будет чтобы только уже более также мог этом как могут после быть она они из где может между над ещё но как который которая которое которые эти этом среди также по через такого может который при этом например либо какой ничего даже своих тех них тем том этот всех другой части его ее был стать чего там того может этом значит может даже стало всё него том они при этом тоже можно даже через особенно таких является находится имеет этом только еще при этом также таких какой некоторых другими случае виде более того'.split())
    _REF = ('нет информации', 'нет точн', 'не указан', 'не содержит', 'не упомина', 'нет данных', 'нет сведений', 'не предоставл', 'не приводит', 'не называ', 'отсутствует', 'отсутствуют', 'не уточн', 'не опис', 'нет прям', 'не сообщ', 'не представлен', 'неизвестн', 'недостаточ', 'невозможно', 'затруднительн', 'нельзя определ', 'трудно сказ', 'не могу', 'не удалось', 'уточните')
    _SOURCE = ('документ', 'текст', 'контекст', 'информац', 'предоставлен', 'представленн', 'материал', 'сведен', 'согласно')
    _MODAL = ('могут', 'может', 'часто', 'например', 'возможно', 'мог бы', 'в частности', 'зависит', 'обычно', 'иногда', 'в целом', 'можно', 'различн', 'вероятн', 'предполож', 'некотор', 'включая', 'среди', 'как правило', 'считается', 'бывает', 'возможн', 'однако')
    _CAUSE = ('так как', 'поскольку', 'поэтому', 'связано', 'способств', 'позволя', 'чтобы', 'вследствие', 'приводит', 'результат', 'влияет', 'связи', 'в связи', 'из-за', 'благодаря', 'обеспеч', 'необходимо', 'для того', 'использу')
    _NEG = frozenset('не нет никогда нигде нельзя запретил запрещено невозможно без отсутствует ни никто'.split())
    _SCOPE = frozenset('все каждый всегда только исключительно любой некоторые иногда многие единственный первый последний самый'.split())
    _PUN = '–-—_.,:;?!…«»[](){}“”\\"\'*=<>|/~+•●'
    
    def _norm(token, cache):
        cached = cache.get(token)
        if cached is not None:
            return cached
        clean = token.strip(_PUN)
        name = int(bool(clean) and clean[0].isupper() and (len(clean) > 1))
        lower = clean.lower().replace('ё', 'е')
        digit = bool(_DEC.search(lower))
        if digit:
            lower = lower.replace(',', '.')
        key = stem(lower) if len(lower) > 3 and (not digit) else lower
        h = zlib.crc32((key or token).encode()) & 65535
        out = (lower, key, h, int(len(lower) > 2 and lower not in _STOP or digit), int(digit), name)
        if len(cache) < 16000 and len(token) <= 256:
            cache[token] = out
        return out
    
    def _walk_segments(a):
        st=0
        locations=[]
        units=[]
        last=n=0
        has_breaks=('\n' in a or '\r' in a)
        for m in _TOK.finditer(a):
            start,end=m.span()
            token=m.group()
            if n>st and has_breaks and (a[last] in '\n\r' if start==last+1 else _SPLIT.search(a,last,start)):
                units.append((st,n))
                st=n
            n+=1
            locations.append((start,end,token))
            last=end
            ch=token[-1]
            if n-st>=96 or ((ch in '.!?…' or (ch in "\"»')]" and _END.search(token))) and
                           not (token.lower() in _ABBR or (len(token)==2 and token[0].isupper() and ch=='.'))):
                units.append((st,n));st=n
            if n==256:
                if st<n:units.append((st,n))
                yield locations,units
                st=n=0
                locations=[];units=[]
        if n:
            if st<n:units.append((st,n))
            yield locations,units
    def _segments(a):
        # Immutable views shared by text and feature analysis during one operation.
        memo=_seg_request.get()
        if memo is None or len(a)>262144:return _walk_segments(a)
        prior=memo.get(a)
        if prior is None:
            if len(memo)>=2:return _walk_segments(a)
            prior=memo[a]=tuple(_walk_segments(a))
        return iter(prior)
    
    def _doc(d, cache):
        text = _HDR.sub('\n', d)
        words = set()
        roots = {}
        pre = set()
        letters = []
        one, two, three, anchors, before, after = ({}, {}, {}, {}, {}, {})
        prev = older = -1
        signs = 0
        chunk = 0
        stop = 0
        for m in _TOK.finditer(text):
            if _SPLIT.search(text, stop, m.start()):
                chunk += 1
            stop = m.end()
            raw = m.group()
            word, root, h, content, digit, name = _norm(raw, cache)
            j = len(letters)
            words.add(word)
            if content:
                pre.add(word[:4])
                roots[root] = roots.get(root, 0) + 1
            anchors[h] = (j, chunk)
            letters.append(h)
            one[h] = one.get(h, 0) + 1
            if prev >= 0:
                pair = prev << 16 | h
                two[pair] = two.get(pair, 0) + 1
                before[pair] = (j, chunk)
                if older >= 0:
                    triple = older << 32 | pair
                    three[triple] = three.get(triple, 0) + 1
                    after[triple] = (j, chunk)
            signs += int(word in _NEG)
            older, prev = (prev, h)
            if raw[-1] in '.?!':
                chunk += 1
        return (text, words, roots, pre, letters, one, two, three, anchors, before, after, signs, chunk)
    
    def _next_counts(doc, rows, history):
        """Return exact mass cardinalities and position-specific context cosine.

        Positions of the same group share a logit. Group expansion is analytical.
        Projections in the aligned five-slot contexts use (offset, word bucket)
        coordinates. Causal gate sizes use no current or future answer symbol.
        """
        text, words, roots, pre, seq, dc, db, dt, anchors, before, after, signs, parts = doc
        n = len(seq)
        tail1 = seq[-1] if n else -1
        tail2 = seq[-2] << 16 | seq[-1] if n > 1 else -1
        hist, pairs, total, prev, older = history
        keys = [u[2] for u in rows]
        size = len(rows)
        lm = []
        links = []
        for i, h in enumerate(keys):
            pb = older << 16 | prev
            p = prev << 16 | h
            q = pb << 16 | h
            dn = dc.get(prev, 0) - (prev == tail1) if prev >= 0 else 0
            tn = db.get(pb, 0) - (pb == tail2) if pb >= 0 else 0
            an = hist.get(prev, 0) - 1 if prev >= 0 else 0
            hits = dc.get(h, 0)
            du = db.get(p, 0)
            dv = dt.get(q, 0)
            j = -1
            cosine = 0.0
            part = -1
            if hits:
                if dv:
                    j, part = after[q]
                elif du:
                    j, part = before[p]
                elif i + 1 < size and h << 16 | keys[i + 1] in before:
                    k, part = before[h << 16 | keys[i + 1]]
                    j = k - 1
                else:
                    j, part = anchors[h]
                al = (i if i < 2 else 2) + (size-i-1 if i+3>size else 2) + 1
                dl = (j if j < 2 else 2) + (n-j-1 if j+3>n else 2) + 1
                equal = 1
                if i and j and (seq[j - 1] == keys[i - 1]):
                    equal += 1
                if i > 1 and j > 1 and (seq[j - 2] == keys[i - 2]):
                    equal += 1
                if i + 1 < size and j + 1 < n and (seq[j + 1] == keys[i + 1]):
                    equal += 1
                if i + 2 < size and j + 2 < n and (seq[j + 2] == keys[i + 2]):
                    equal += 1
                cosine = equal / math.sqrt(al * dl)
            links.append((j, part))
            count=hist.get(h,0)
            joint=pairs.get(p,0)
            lm.append((n,dn,tn,total,an,hits,du,dv,count,joint,cosine))
            hist[h]=count+1
            if prev >= 0:
                pairs[p]=joint+1
            older, prev = (prev, h)
            total += 1
        history[2:] = [total, prev, older]
        return (lm, links)
    
    def channels(lm,theta):
        log=math.log;exp=math.exp
        o0,o1,o2,o3,o4=theta[:5]
        s0,s1,s2,s3,s4=theta[5:10]
        n0=lm[0][0] if lm else 0
        # The document token count is invariant across a single answer block.
        if n0:
            z=o0+s0/(1+n0)
            w0=exp(z)
            h0=w0*(log(n0)-z)
        else:w0=h0=0.
        features=[]
        for row in lm:
            assert row[0]==n0
            norm=1.+w0
            mass=w0
            pd=w0*row[5]/n0 if n0 else 0.
            pa=1./65536
            entropy=h0
            outputs=1+n0
            n=row[1]
            if n:
                z=o1+s1/(1+n)
                weight=exp(z)
                norm+=weight
                entropy+=weight*(log(n)-z)
                outputs+=n
                mass+=weight
                pd+=weight*row[6]/n
            n=row[2]
            if n:
                z=o2+s2/(1+n)
                weight=exp(z)
                norm+=weight
                entropy+=weight*(log(n)-z)
                outputs+=n
                mass+=weight
                pd+=weight*row[7]/n
            n=row[3]
            if n:
                z=o3+s3/(1+n)
                weight=exp(z)
                norm+=weight
                entropy+=weight*(log(n)-z)
                outputs+=n
                pa+=weight*row[8]/n
            n=row[4]
            if n:
                z=o4+s4/(1+n)
                weight=exp(z)
                norm+=weight
                entropy+=weight*(log(n)-z)
                outputs+=n
                pa+=weight*row[9]/n
            l=log(norm)
            total=pd+pa
            features.append(((l+entropy/norm)/log(outputs) if outputs>1 else 0.,mass/norm,row[10],-log(total/norm),pd/total))
        return features
    
    def _cues(s):
        t = s.lower()
        return (sum((x in t for x in _REF)), sum((x in t for x in _SOURCE)), sum((x in t for x in _MODAL)), sum((x in t for x in _CAUSE)), int(any((x in t[:98] for x in _REF))), int('однако' in t), int('например' in t), int('можно' in t), int('может' in t or 'могут' in t), int('документ' in t), int('предоставлен' in t), int('информац' in t), int('контекст' in t), int('не ' in t), int('нет ' in t), int('данн' in t), int('работ' in t), int('необходим' in t), int('также' in t), int('так как' in t or 'поскольку' in t), int('например' in t[:28]), int(':' in s), int('?' in s), int('«' in s or '"' in s), int('*' in s), int('—' in s), int('(' in s), s.count('\n'), s.count(','), s.count(';'), s.count('.'), s.count(' '), sum((c.isupper() for c in s)) / max(1, len(s)))
    
    def _static(s, doc, rows, lm, links):
        src, words, roots, pre, seq, dc, db, dt, anchors, before, after, signs, parts = doc
        n = len(rows)
        m = len(seq)
        lengths = len(s)
        fw = set()
        all_terms = set()
        seen = set()
        top = {}
        win = {}
        exact = same = stemmed = prefix = content = cs = ce = 0
        missing = run = best = maxgap = 0
        absent = digits = absent_name = names = neg = scope = 0
        upper = alpha = rare = common = 0
        first = last = delta = 0
        n2 = n3 = match = 0
        tail = 0
        previous = -1000
        for i, (x, tok, link) in enumerate(zip(rows, lm, links)):
            word, root, h, keep, num, cap = x
            present = bool(tok[5])
            raw = word in words
            all_terms.add(root)
            exact += raw
            same += present
            n2 += tok[6] > 0 and i > 0
            n3 += tok[7] > 0 and i > 1
            run = run + 1 if i and tok[6] else int(present)
            best = max(run, best)
            neg += word in _NEG
            scope += word in _SCOPE
            alpha += len(word) > 7
            if not keep:
                continue
            content += 1
            upper += cap
            names += bool(cap and i)
            digits += num
            absent += bool(num and (not raw))
            absent_name += bool(cap and i and (not present))
            j, g = link
            fw.add(root)
            cs += raw
            prefix += word[:4] in pre
            if root in roots:
                stemmed += 1
                seen.add(root)
                rare += roots[root] == 1
                common += roots[root] > 2
                top[g] = top.get(g, 0) + 1
                wi = j // 30
                win[wi] = win.get(wi, 0) + 1
                match += int(0 < j - previous <= 7)
                previous = j
                tail = 0
                delta += max(j, 0)
                first += i * 2 < n
                last += i * 2 >= n
                ce += i < 4
            else:
                tail += 1
                maxgap = max(tail, maxgap)
                missing += 1
        u = max(1, content)
        v = max(1, len(fw))
        z = max(1, stemmed)
        concentration = max(top.values(), default=0)
        window = max(win.values(), default=0)
        return (math.log1p(m), math.log1p(len(src)), math.log1p(n), math.log1p(lengths), n / max(m, 1), lengths / max(len(src), 1), lengths / n, n, content, content / n, alpha / n, len(fw), len(fw) / u, len(all_terms) / n, len(seen), len(seen) / v, len(seen) / max(1, len(roots)), len(fw) - len(seen), exact / n, same / n, cs / u, stemmed / u, prefix / u, (stemmed - cs) / u, (prefix - stemmed) / u, missing, rare, common, rare / u, common / u, first / u, last / u, (last - first) / u, ce, digits, absent, absent / max(1, digits), digits / n, names, absent_name, absent_name / max(1, names), names / n, upper / n, n2 / max(1, n - 1), n3 / max(1, n - 2), n2, n3, n2 / max(1, same), best, best / n, maxgap, maxgap / u, len(top), len(top) / u, concentration, concentration / u, concentration / z, window, window / u, window / z, match / u, match / z, delta / (max(m, 1) * z), math.log1p(parts), parts / max(1, m), signs / max(1, m), neg, scope, neg / n, int(neg > 0 and signs == 0), absent + absent_name, absent + missing + absent_name) + _cues(s)
    
    def _averaged(rows):
        n = len(rows)
        out = []
        for x in zip(*rows):
            mean = sum(x) / n
            out.extend((mean, min(x), max(x), sum((t * t for t in x)) / n - mean * mean, x[0], x[-1]))
        return tuple(out)
    
    def _fixed(xs):
        return tuple((round(max(-2000.0, min(2000.0, x)) * 4096) for x in xs))
    
    def prepare(a, d):
        """Streaming request-local preprocessing. Returns no document identifiers."""
        cache = {}
        doc = _doc(d, cache)
        src = doc[0]
        copied = a.strip() in src
        literal = set()
        if not copied:
            for loc, us in _segments(src):
                for l, r in us:
                    literal.add(src[loc[l][0]:loc[r - 1][1]])
        history = [{}, {}, 0, -1, -1]
        for loc, us in _segments(a):
            rows = [_norm(x, cache) for _, _, x in loc]
            lm, links = _next_counts(doc, rows, history)
            n = len(rows)
            whole = a[loc[0][0]:loc[-1][1]]
            total = _static(whole, doc, rows, lm, links)
            units = []
            bounds = []
            for i, (l, r) in enumerate(us):
                start = loc[l][0]
                end = loc[r - 1][1]
                s = a[start:end]
                direct = copied or s in literal
                u = total if r - l == n else _static(s, doc, rows[l:r], lm[l:r], links[l:r])
                units.append((l, r, start, end - 1, direct))
                bounds.append(u)
            extra = (len(units), sum((u[4] for u in units)), sum((r - l for l, r, _, _, c in units if c)) / n, max((r - l for l, r, _, _, _ in units)) / n, min((r - l for l, r, _, _, _ in units)) / n)
            for j in (15, 18, 21, 25, 35, 39, 43, 44, 51, 56, 66, 72, 73, 74, 75):
                values = [x[j] for x in bounds]
                extra += (min(values), max(values), sum(values) / len(values), values[-1] - values[0])
            yield dict(bounds=units, coords=[(l, r - 1) for l, r, _ in loc], lm=lm, block=_fixed(total + extra), local=[_fixed(u) for u in bounds])
    
    def matrix(block, theta):
        channels_t = channels(block['lm'], theta)
        n = len(channels_t)
        g = _averaged(channels_t)
        v = block['block'] + _fixed(g)
        local = []
        for i, (l, r, start, end, direct) in enumerate(block['bounds']):
            f = g if r - l == n else _averaged(channels_t[l:r])
            props = (i, l / n, r / n, (r - l) / n, int(i == 0), int(r == n), int(direct))
            local.append(block['local'][i] + _fixed(props + f + tuple((x - y for x, y in zip(f, g)))) + v)
        return (v, local, channels_t)
    
    def forest(trees, vector):
        a = b = 0
        for nodes in trees:
            i = 0
            while True:
                key, cut, j = nodes[i]
                if key < 0:
                    a += cut
                    b += j
                    break
                if vector[key] <= cut:
                    i += 1
                else:
                    i = j
        scale = len(trees) * 1000000
        return (a / scale, b / scale)
    
    def linear(reg, vector):
        mu, inverse, coef = reg
        x = [max(-4.0, min(4.0, (t - m) * q)) for t, m, q in zip(vector, mu, inverse)]
        a = []
        for w in coef:
            z = w[-1] + sum((v * y for v, y in zip(w, x)))
            a.append(1.0 / (1.0 + math.exp(-max(-40.0, min(40.0, z)))))
        return a
    
    def predict(block, model):
        features, units, tok = matrix(block, model['theta'])
        predictions = {}
        if 'E' in model:
            g, l = model['E']
            a, b = forest(g, features)
            predictions['E'] = (a, b, tuple((forest(l, x)[0] for x in units)))
        if 'R' in model:
            g, l = model['R']
            a, b = linear(g, features)
            predictions['R'] = (a, b, tuple((linear(l, x)[0] for x in units)))
        if 'R' in model and 'E' in model:
            a, b, l = predictions['E']
            x, y, u = predictions['R']
            predictions['X'] = ((a + x) * 0.5, (b + y) * 0.5, tuple((0.5 * (p + q) for p, q in zip(l, u))))
        return (predictions, tok)
    
    def risks(pred):
        p, d, local = pred
        return ((p, 0.5 * (p + d), d), (local, tuple((0.5 * (x + d) for x in local)), tuple((0.25 * (3 * x + p) for x in local))))
    
    def regions(bounds, values, cut):
        """Local, best contiguous, per-evidence-run envelope and best total gain."""
        marked = []
        prior = False
        for i, (u, v) in enumerate(zip(bounds, values)):
            chosen = not u[4] and v >= cut
            if chosen:
                if prior:
                    marked[-1][1] = i
                else:
                    marked.append([i, i])
            prior = chosen
        if not marked:
            return ((), (), (), ())
        active = None
        envelope = []
        best = None
        best0 = None
        best0range = None
        start_run = None
        current = 0.0
        for left, right in marked:
            dense = sum(((bounds[k][1] - bounds[k][0]) * (values[k] - cut) for k in range(left, right + 1)))
            key = (dense, bounds[right][1] - bounds[left][0], -left)
            if best0 is None or key > best0:
                best0 = key
                best0range = (left, right)
            if active is None or any((bounds[k][4] for k in range(active + 1, left))):
                envelope.append([left, right])
                current = dense
                start_run = left
            else:
                envelope[-1][1] = right
                gap = sum(((bounds[k][1] - bounds[k][0]) * (values[k] - cut) for k in range(active + 1, left)))
                if current + gap < 0:
                    current = dense
                    start_run = left
                else:
                    current += gap + dense
            active = right
            key = (current, bounds[right][1] - bounds[start_run][0], -start_run)
            if best is None or key > best:
                best = key
                optimum = (start_run, right)
        return (tuple(map(tuple, marked)), (best0range,), tuple(map(tuple, envelope)), (optimum,))
    
    def offsets(bounds, regions):
        return tuple(((bounds[l][2], bounds[r][3]) for l, r in regions))
    
    def decide(bounds, predictions, recipe):
        name, gate, mode, cut, threshold, policy = recipe
        gs, ls = risks(predictions[name])
        if gs[gate] < cut:
            return ()
        return offsets(bounds, regions(bounds, ls[mode], threshold)[policy])
    return _Namespace(stem=stem,_TOK=_TOK,_HDR=_HDR,_CLEAN=_CLEAN,_DEC=_DEC,_END=_END,_SPLIT=_SPLIT,_ABBR=_ABBR,_STOP=_STOP,_REF=_REF,_SOURCE=_SOURCE,_MODAL=_MODAL,_CAUSE=_CAUSE,_NEG=_NEG,_SCOPE=_SCOPE,_PUN=_PUN,_norm=_norm,_segments=_segments,_doc=_doc,_next_counts=_next_counts,channels=channels,_cues=_cues,_static=_static,_averaged=_averaged,_fixed=_fixed,prepare=prepare,matrix=matrix,forest=forest,linear=linear,predict=predict,risks=risks,regions=regions,offsets=offsets,decide=decide)
_lib_ground=_assemble_ground()

def _assemble_monotone():
    """Monotone, training-isolated alignment estimators. No package weights."""
    base = _lib_ground
    import math, re
    _REFUSAL = _bind(6, '(?:\\bнет\\s+(?:(?:точн\\w+|прям\\w+|подробн\\w+|достаточн\\w+|конкретн\\w+)\\s+)?(?:информац\\w*|ответ\\w*|упоминан\\w*|данных|сведени\\w*)|\\bне\\s+(?:указан[оаы]?|говорится|известно|представлен[аоы]?|содержит(?:ся|ся ли)?|упомянут[оаы]?|сообщается|описывается|приводится|упомина\\w+|назван[оаы]?|дается|даётся|уточняется|приведен[оаы]?|приведён[оаы]?|удалось найти)|\\bотсутству\\w+\\s+(?:сведен\\w+|информац\\w+|данные)|\\b(?:нельзя|невозможно)\\s+(?:точно\\s+)?(?:сказать|установить|определить|ответить)|недостаточно\\s+(?:сведений|данных|информации))\\b', re.I)
    _CONTRAST = _bind(7, '\\b(?:но|хотя|однако|зато|впрочем|тем не менее|при этом|кроме того|также)\\b|[;:]', re.I)
    _ATTRIBUTION = _bind(8, '(?:текст|информац|документ|предостав|контекст|источник|данн|ответ|материал)', re.I)
    
    def abstains(s):
        m = _REFUSAL.search(s)
        if not m:
            return False
        if _CONTRAST.search(s, m.end()):
            return False
        return m.start() < 9 or (bool(_ATTRIBUTION.search(s[:m.end()])) and (not _CONTRAST.search(s, 0, m.start())))
    
    def summary(s, rows, lm, ch, n_doc, extra=True):
        n = len(rows)
        bi = tri = zero = total = m = names = lost = nums = 0
        real = miss = negnum = 0
        longest = run = orders = 0
        for i, (x, t) in enumerate(zip(rows, lm)):
            found = bool(t[5])
            bi += i > 0 and bool(t[6])
            tri += i > 1 and bool(t[7])
            if x[3]:
                total += 1
                m += not found
                if x[5] and i:
                    names += 1
                    lost += not found
                if x[4]:
                    nums += 1
                    negnum += not found
            if x[0]:
                real += 1
                miss += not found
            if not found:
                run += 1
                zero += 1
                if run > longest:
                    longest = run
            else:
                run = 0
        M = zero / n
        B = 1.0 - bi / (n - 1) if n > 1 else M
        T = 1.0 - tri / (n - 2) if n > 2 else B
        U = m / max(1, total)
        N = m / (m + 4)
        X = 1.0 - sum((x[2] for x in ch)) / n
        Y = 1.0 - sum((x[4] for x in ch)) / n
        L = min(1.0, math.log1p(n) / 4.394449154672439)
        P = int(negnum > 0)
        Q = int(lost > 0)
        features = (B, T, M, U, N, X, Y, L, P, Q)
        if not extra:
            return features
        code = s.lower()
        hinges = tuple((max(0.0, x - y) for x in features[:8] for y in (0.25, 0.5, 0.75)))
        words = (sum((z in code for z in base._MODAL)), sum((z in code for z in base._CAUSE)), sum((z in code for z in base._SOURCE)))
        ln = sum((x[3] and len(x[0]) >= 7 for x in rows))
        unsupported_long = sum((x[3] and len(x[0]) >= 7 and (not t[5]) for x, t in zip(rows, lm)))
        signals = (miss / max(1, real), min(1, miss / 12), min(1, miss / 3), min(1, n / 64), longest / (longest + 2), lost / max(1, names), negnum / max(1, nums), min(1.0, math.log1p(n_doc) / 7.0), n / (n + n_doc), float(nums > 0), float(names > 0), float(':' in code), float('\n' in code), float('*' in code), float('однако' in code), float('например' in code), float('необходимо' in code), float('различн' in code), float('можно' in code), float('предоставлен' in code), float('информац' in code), float('также' in code), float(not abstains(s)), float('?' not in code), min(1.0, words[0] / 3.0), min(1.0, words[1] / 3.0), min(1.0, words[2] / 3.0), unsupported_long / max(1, ln), sum((x[3] for x in ch)) / (14 * n), max((x[0] for x in ch)), 1.0 - min((x[1] for x in ch)))
        return features + hinges + signals
    
    def design(a, b, channels, extra=True, word_cache=None):
        if word_cache is None:
            word_cache = {}
        rows = [base._norm(a[l:r + 1], word_cache) for l, r in b['coords']]
        n_doc = b['lm'][0][0]
        broad = summary(a[b['coords'][0][0]:b['coords'][-1][1] + 1], rows, b['lm'], channels, n_doc, extra)
        bounds = []
        units = []
        for l, r, start, end, copied in b['bounds']:
            text = a[start:end + 1]
            veto = copied or abstains(text)
            bounds.append((l, r, start, end, veto))
            local = broad if r - l == len(rows) else summary(text, rows[l:r], b['lm'][l:r], channels[l:r], n_doc, extra)
            units.append(local)
        return (bounds, broad, units)
    
    def project(x, key):
        if key == 'R':
            return x
        return x[:10]
    
    def logistic(x, w):
        t = sum((k * y for k, y in zip(x, w))) + w[-1]
        return 1.0 / (1.0 + math.exp(-max(-40.0, min(40.0, t))))
    
    def score(x, name):
        B, T, M, U, N, X, Y, L, P, Q = x[:10]
        if name == 'K':
            return 0.62 * B + 0.12 * T + 0.12 * U + 0.08 * X + 0.06 * Y
        if name == 'V':
            return 0.34 * B + 0.26 * M + 0.1 * U + 0.16 * N + 0.08 * X + 0.06 * Y
        if name == 'D':
            return min(1.0, 0.42 * B + 0.15 * T + 0.13 * M + 0.1 * N + 0.1 * X + 0.05 * Y + 0.05 * L + 0.14 * P + 0.06 * Q)
        raise KeyError(name)
    
    def predict(des, model, name):
        bounds, broad, units = des
        if name in 'KVD':
            u = score(broad, name)
            v = [score(x, name) for x in units]
        else:
            p, q = model[name]
            features = project(broad, name)
            u = logistic(features, p)
            v = [logistic(project(x, name) + features, q) for x in units]
        return (0.0 if all((b[4] for b in bounds)) else u, tuple((0.0 if b[4] else y for y, b in zip(v, bounds))))
    
    def local(u, v, cut, mode):
        if mode == 0 or (mode == 2 and u < cut + 0.075):
            return v
        if mode == 1:
            return tuple(((u + x) / 2 for x in v))
        return tuple((max(u, x) for x in v))
    
    def decide(bounds, output, recipe):
        name, cut, mode, threshold, policy = recipe
        u, v = output[name]
        if u < cut:
            return ()
        return base.offsets(bounds, base.regions(bounds, local(u, v, cut, mode), threshold)[policy])
    return _Namespace(_REFUSAL=_REFUSAL,_CONTRAST=_CONTRAST,_ATTRIBUTION=_ATTRIBUTION,abstains=abstains,summary=summary,design=design,project=project,logistic=logistic,score=score,predict=predict,local=local,decide=decide)
_lib_monotone=_assemble_monotone()

def _assemble_density():
    """Length costs for answer existence and local span decisions."""
    import math
    mon = _lib_monotone
    base = _lib_ground
    KEYS = 'KDABEF'
    
    def measures(x, ch):
        B, T, M, U, N, X, Y, L, P, Q = x[:10]
        k = mon.score(x, 'K')
        d = mon.score(x, 'D')
        v = mon.score(x, 'V')
        n = len(ch)
        h = sum((t[0] for t in ch)) / n
        g = 1.0 - sum((t[1] for t in ch)) / n
        z = min(1.0, sum((t[3] for t in ch)) / (14 * n))
        e = min(1.0, 0.52 * B + 0.12 * T + 0.08 * U + 0.08 * M + 0.08 * X + 0.04 * Y + 0.04 * z + 0.02 * h + 0.02 * g + 0.15 * P + 0.06 * Q)
        f = min(1.0, 0.45 * B + 0.13 * T + 0.09 * M + 0.09 * U + 0.08 * X + 0.06 * N + 0.04 * z + 0.03 * h + 0.03 * g + 0.1 * P + 0.06 * Q)
        return (k, d, (k + d) / 2, (d + v) / 2, e, f)
    
    def adjustments(n, ndoc):
        r = max(-2.0, min(2.0, math.log2(n / 40)))
        s = max(-2.0, min(2.0, math.log2(max(1, ndoc) / 200)))
        return (0.0, 0.04 * r, 0.08 * r, 0.04 * s, 0.04 * (r + s), 0.04 * (r - s))
    
    def data(a, b, theta):
        ch = base.channels(b['lm'], theta)
        bounds, broad, units = mon.design(a, b, ch, False)
        u = measures(broad, ch)
        local = [measures(x, ch[l:r]) for x, (l, r, *_) in zip(units, bounds)]
        values = tuple((tuple((row[j] for row in local)) for j in range(6)))
        terms = adjustments(len(ch), b['lm'][0][0])
        return ((bounds, terms, u, values), ch)
    
    def wide(bounds, v):
        items = base.regions(bounds, v, 0.0)[0]
        if not items:
            return ()
    
        def score(x):
            l, r = x
            return (sum(((bounds[i][1] - bounds[i][0]) * v[i] for i in range(l, r + 1))), bounds[r][1] - bounds[l][0], -l)
        return (max(items, key=score),)
    
    def options(bounds, v, b):
        all_groups, best, _, opt = base.regions(bounds, v, b)
        if not best:
            rows = [i for i, x in enumerate(bounds) if not x[-1]]
            if rows:
                x = max(rows, key=lambda i: (v[i], bounds[i][1] - bounds[i][0], -i))
                all_groups = best = opt = ((x, x),)
        return (best, opt, all_groups, best)
    
    def decide(data, recipe):
        key, adjust, gate, b, mode = recipe
        bounds, terms, u, locals_ = data
        i = KEYS.index(key)
        cut = gate + terms[adjust]
        if u[i] < cut:
            return ()
        v = locals_[i]
        if mode == 3 and u[i] >= cut + 0.1:
            groups = wide(bounds, v)
        else:
            groups = options(bounds, v, b)[mode]
        return base.offsets(bounds, groups)
    return _Namespace(KEYS=KEYS,measures=measures,adjustments=adjustments,data=data,wide=wide,options=options,decide=decide)
_lib_density=_assemble_density()

def _assemble_lean():
    """Lean form of the original F and C path. Request-owned memory only."""
    base = _lib_ground
    mon = _lib_monotone
    density = _lib_density
    
    def docindex(source, cache, literal, identical):
        letters = []
        one = {}
        two = {}
        three = {}
        positions = {}
        pairs = {}
        triples = {}
        prev = older = -1
        for loc, units in base._segments(source):
            if not identical:
                for l, r in units:
                    literal.add(source[loc[l][0]:loc[r - 1][1]])
            for _, _, raw in loc:
                item = cache.get(raw)
                h = item[2] if item is not None else base._norm(raw, cache)[2]
                j = len(letters)
                position = (j, 0)
                letters.append(h)
                positions[h] = position
                one[h] = one.get(h, 0) + 1
                if prev >= 0:
                    pair = prev << 16 | h
                    two[pair] = two.get(pair, 0) + 1
                    pairs[pair] = position
                    if older >= 0:
                        triple = older << 32 | pair
                        three[triple] = three.get(triple, 0) + 1
                        triples[triple] = position
                older, prev = (prev, h)
        return (None, None, None, None, letters, one, two, three, positions, pairs, triples, None, None)
    
    def prepare(a, d):
        src = base._HDR.sub('\n', d)
        identical = a.strip() in src
        cache = {}
        copied = set()
        idx = docindex(src, cache, copied, identical)
        history = [{}, {}, 0, -1, -1]
        for loc, us in base._segments(a):
            rows = [base._norm(x, cache) for _, _, x in loc]
            lm, _ = base._next_counts(idx, rows, history)
            units = []
            for l, r in us:
                start = loc[l][0]
                end = loc[r - 1][1]
                units.append((l, r, start, end - 1, identical or a[start:end] in copied))
            yield (dict(bounds=units, coords=[(l, r - 1) for l, r, _ in loc], lm=lm), rows)
    
    def design(a, b, channels, rows, extra=False):
        n_doc = b['lm'][0][0]
        broad = mon.summary(a[b['coords'][0][0]:b['coords'][-1][1] + 1], rows, b['lm'], channels, n_doc, extra)
        bounds = []
        units = []
        for l, r, start, end, copied in b['bounds']:
            text = a[start:end + 1]
            veto = copied or mon.abstains(text)
            bounds.append((l, r, start, end, veto))
            local = broad if r - l == len(rows) else mon.summary(text, rows[l:r], b['lm'][l:r], channels[l:r], n_doc, extra)
            units.append(local)
        return (bounds, broad, units)
    
    def data(a, b, rows, theta):
        ch = base.channels(b['lm'], theta)
        bounds, broad, units = design(a, b, ch, rows)
        u = density.measures(broad, ch)
        local = [density.measures(x, ch[l:r]) for x, (l, r, *_) in zip(units, bounds)]
        values = tuple((tuple((row[j] for row in local)) for j in range(6)))
        terms = density.adjustments(len(ch), b['lm'][0][0])
        return ((bounds, terms, u, values), ch)
    return _Namespace(docindex=docindex,prepare=prepare,design=design,data=data)
_lib_lean=_assemble_lean()

def _assemble_russian():
    """Small local Russian Porter/Snowball-style stemmer for support comparisons.
    
    This is language morphology, not a lemmatized fact/acceptance phrase table.
    The fitted ranker's frozen features continue to use module.stem unchanged.
    """
    import re
    VOWELS = 'аеиоуыэюя'
    PERFECTIVE = _bind(9, '(?:ив|ыв)(?:шись|ши)?$')
    PERFECTIVE_A = _bind(10, '(?<=[ая])в(?:шись|ши)?$')
    REFLEXIVE = _bind(11, '(?:ся|сь)$')
    ADJECTIVE = _bind(12, '(?:ими|ыми|его|ого|ему|ому|ее|ие|ые|ое|ей|ий|ый|ой|ем|им|ым|ом|их|ых|ую|юю|ая|яя|ою|ею)$')
    PARTICIPLE = _bind(13, '(?:ивш|ывш|ующ)$')
    PARTICIPLE_A = _bind(14, '(?<=[ая])(?:ем|нн|вш|ющ|щ)$')
    VERB = _bind(15, '(?:ейте|уйте|ила|ыла|ена|ите|или|ыли|ило|ыло|ено|ены|ить|ыть|ишь|уют|ует|ей|уй|ил|ыл|им|ым|ен|ят|ит|ыт|ую|ю)$')
    VERB_A = _bind(16, '(?<=[ая])(?:ете|йте|ешь|нно|ла|на|ли|ем|ло|но|ет|ны|ть|й|л|н)$')
    NOUN = _bind(17, '(?:иями|ией|иям|ием|иях|ями|ами|его|ого|ью|ию|ия|ья|ев|ов|ие|ье|еи|ии|ей|ой|ий|ям|ем|ам|ом|ах|ях|а|е|и|й|о|у|ы|ь|ю|я)$')
    
    def region(word, start):
        for index in range(start + 1, len(word)):
            if word[index - 1] in VOWELS and word[index] not in VOWELS:
                return index + 1
        return len(word)
    
    def russian_stem(word):
        word = word.lower().replace('ё', 'е')
        if not re.fullmatch('[а-я]+', word):
            return word
        rv_start = next((i + 1 for i, char in enumerate(word) if char in VOWELS), len(word))
        r2_start = region(word, region(word, 0))
        prefix, rv = (word[:rv_start], word[rv_start:])
        removed = PERFECTIVE.sub('', rv)
        if removed == rv:
            removed = PERFECTIVE_A.sub('', rv)
        if removed != rv:
            rv = removed
        else:
            rv = REFLEXIVE.sub('', rv)
            adjective = ADJECTIVE.sub('', rv)
            if adjective != rv:
                rv = PARTICIPLE_A.sub('', PARTICIPLE.sub('', adjective))
            else:
                verb = VERB.sub('', rv)
                if verb == rv:
                    verb = VERB_A.sub('', rv)
                rv = NOUN.sub('', rv) if verb == rv else verb
        rv = re.sub('и$', '', rv)
        result = prefix + rv
        derivation = re.search('ость?$', result)
        if derivation and derivation.start() >= r2_start:
            result = result[:derivation.start()]
        result = re.sub('ейше?$', '', result)
        result = re.sub('нн$', 'н', result)
        return re.sub('ь$', '', result)
    return _Namespace(VOWELS=VOWELS,PERFECTIVE=PERFECTIVE,PERFECTIVE_A=PERFECTIVE_A,REFLEXIVE=REFLEXIVE,ADJECTIVE=ADJECTIVE,PARTICIPLE=PARTICIPLE,PARTICIPLE_A=PARTICIPLE_A,VERB=VERB,VERB_A=VERB_A,NOUN=NOUN,region=region,russian_stem=russian_stem)
_lib_russian=_assemble_russian()

def _assemble_facts():
    """Local fact matching with explicit argument, number and scope operators.
    
    No learned constants or cross-request state. Character offsets refer to the input.
    """
    import math
    import re
    base = _lib_ground
    mon = _lib_monotone
    from spanver.module import NUMBER_WORDS_DIGITS
    russian_stem = _lib_russian.russian_stem
    _SYMS = _bind(18, '(?<!\\w)[+\\-−]?(?:\\d{1,3}(?:[ \\u00a0\\u202f]\\d{3})+|\\d+)(?:[.,]\\d+)?|[^\\W\\d_]+(?:-[^\\W\\d_]+)*|[%№]', re.U)
    _GROUPS = _bind(19, '[ \\u00a0\\u202f]')
    _NUM_RE = _bind(20, '[0-9]')
    _CONNECT = _bind(21, ';(?:[ \\t]+)?|,[ \\t]+(?=(?:но|зато|а|хотя|однако|прич[её]м|при этом|тем не менее|также|кроме того|вместе с тем)\\b)', re.I)
    _LIST = _bind(22, '^\\s*(?:[-—–*•●]\\s+|[0-9]{1,3}[.)]\\s+)')
    _CITATION = _bind(23, '(?i)\\b((?:документ|источник|текст|фрагмент|раздел|абзац)\\w*)\\s*(?:№\\s*)?\\d+(?!\\d)')
    _FUTURE = _bind(24, '^(?:планир|запланир|предполага|собира|предсто|ожида|намерен|проектир)')
    _EXCL = _bind(25, '^(?:кажд|люб(?:ой|ая|ые|ое|ого)|всяк|единствен)')
    _UNCERTAIN = _bind(26, '^(?:возможн|вероятн|предположительн|приблизительн|неизвестн|частичн|некотор|иногда|порой|отдельн)')
    _FINITE = _bind(27, '(?:л(?:а|о|и)?|[её]т|[ую]т|[аи]т|[ая]т|ется|ются|ится|атся|лся|лась|лись|лось|ены|ила|или)$')
    _NEG = _bind(28, '^(?:отсутств|отрица|отказ)')
    _CAUSE = _bind(29, '\\b(?:(?:прив[её]л(?:а|о|и)?|привод\\w*)\\s+к|вызв\\w*|вызыв\\w*|влеч\\w*|повл[её]к\\w*|послужил\\w* причиной|стало причиной|спровоцир\\w*)\\b', re.I)
    _REV_CAUSE = _bind(30, '\\b(?:из-за|вследствие|по причине|в результате|благодаря|обуслов\\w*|вызван\\w*)\\b', re.I)
    _REV_PREFIX = _bind(31, '^\\s*(?:из-за|вследствие|по причине|в результате|благодаря)\\s+', re.I)
    _ALIASES = ((_bind(32, '(?<!\\w)(?:российск(?:ая|ой|ую) федераци(?:я|и|ю)|росси(?:я|и|ю|ей)|рф)(?!\\w)', re.I), 'AliasRU'), (_bind(33, '(?<!\\w)(?:санкт[- ]петербург(?:а|е|у|ом)?|спб)(?!\\w)', re.I), 'AliasSPB'), (_bind(34, '(?<!\\w)(?:соедин[её]нн(?:ые|ых|ым|ыми) штат(?:ы|ов|ам|ами)(?: америки)?|сша)(?!\\w)', re.I), 'AliasUSA'), (_bind(35, '(?<!\\w)(?:организаци(?:я|и|ю) объедин[её]нных наций|оон)(?!\\w)', re.I), 'AliasUN'))
    _CONNECTORS = frozenset('а и или да но зато также тоже при кроме причем более хотя если так как однако вместе затем после потому благодаря поэтому уже вновь снова все еще только'.split())
    _GLUE = frozenset('с во из на за в до что чтобы у о об обо он она оно этим эту этот такой том те эти тут случае к для его от которого которой возможно вероятно этого тех ко под что несколько согласно я именно между за же по то есть там здесь от на этом только из-за например зато тем менее это этою является являются являлся являлись был была было были есть стал станет стали стала стало относятся где который которые которые при этом как только чем не ни нет ли бы данным данным ее они их до про то также который так да же еще ее таким образом итак следовательно пример впрочем вероятно каждого также даже свою свой данная данные тот может могла мог могут о самых лишь почти все лишь другой чем без другой другие нужно'.split())
    _SCOPE = {'не': 'neg', 'нет': 'neg', 'никак': 'neg', 'никогда': 'neg', 'нельзя': 'ban', 'ни': 'neg', 'без': 'neg', 'никто': 'neg', 'никакой': 'neg', 'только': 'exclusive', 'лишь': 'exclusive', 'исключительно': 'exclusive', 'все': 'all', 'всех': 'all', 'всегда': 'all', 'полностью': 'all', 'каждый': 'all', 'каждая': 'all', 'каждое': 'all', 'часть': 'some', 'часто': 'some', 'несколько': 'some', 'иногда': 'some', 'порой': 'some', 'возможно': 'maybe', 'вероятно': 'maybe', 'может': 'maybe', 'могут': 'maybe', 'могла': 'maybe', 'мог': 'maybe', 'должны': 'require', 'должен': 'require', 'обязан': 'require', 'необходимо': 'require', 'обязательно': 'require', 'будет': 'future', 'будут': 'future', 'предстоит': 'future', 'состоится': 'future', 'планируется': 'future', 'более': 'gt', 'больше': 'gt', 'выше': 'gt', 'свыше': 'gt', 'быстрее': 'gt', 'менее': 'lt', 'меньше': 'lt', 'ниже': 'lt', 'медленнее': 'lt', 'около': 'approx', 'почти': 'approx', 'примерно': 'approx', 'порядка': 'approx', 'ровно': 'exact', 'точно': 'exact', 'раньше': 'earlier', 'ранее': 'earlier', 'позже': 'later', 'позднее': 'later', 'минимум': 'ge', 'максимум': 'le', 'какминимум': 'ge', 'какмаксимум': 'le'}
    _OPPOSITE = (('gt', 'lt'), ('gt', 'le'), ('lt', 'ge'), ('ge', 'le'), ('earlier', 'later'))
    _FAMILY = ((('увелич', 'повыш', 'повыс', 'возрос', 'возраст', 'вырос', 'растет', 'растут', 'рост', 'поднял', 'поднима', 'подъем', 'нараст'), '@delta', 1), (('пониж', 'пониз', 'убыл', 'сниж', 'сниз', 'уменьш', 'сокращ', 'сократ', 'спад', 'упал', 'пада', 'паден', 'убыв'), '@delta', -1), (('разреш', 'допуска', 'допустим', 'дозвол', 'позвол'), '@law', 1), (('запрещ', 'запрет', 'недопустим'), '@law', -1), (('одобр', 'утверд', 'утвержд', 'поддерж'), '@vote', 1), (('отклон', 'отверг'), '@vote', -1), (('откры', 'откро', 'открыв'), '@door', 1), (('закры', 'закро', 'закрыв'), '@door', -1), (('выигр', 'побед'), '@match', 1), (('проигр', 'уступил'), '@match', -1), (('принят', 'принял', 'принима', 'получ'), '@transfer', 1), (('отправ', 'переда', 'передал', 'сдал'), '@transfer', -1), (('нагрел', 'нагрев', 'греет', 'нагреет', 'нагреют'), '@heat', 1), (('охлажд', 'охлад'), '@heat', -1), (('заверш', 'выполн', 'закончил', 'состоял'), '@state', 1), (('отмен', 'прекрат'), '@state', -1), (('подтверд', 'подтвержд', 'доказа', 'доказан'), '@truth', 1), (('опроверг', 'опроверж'), '@truth', -1))
    _ABBR = {'%': 'процент', 'км': 'километр', 'м': 'метр', 'кг': 'килограмм', 'шт': 'штука', 'руб': 'рубль', 'проц': 'процент', 'гг': 'год', 'вв': 'век', 'лет': 'год', 'часов': 'час'}
    _MULT = {'тыс': 3, 'тысяча': 3, 'тысячи': 3, 'тысяч': 3, 'млн': 6, 'миллион': 6, 'миллиона': 6, 'миллионов': 6, 'млрд': 9, 'миллиард': 9, 'миллиарда': 9, 'миллиардов': 9}
    _HEAD = _bind(36, '^\\s*(?:уточните|скажите|поясните|укажите|сообщите|пожалуйста|задайте)\\b', re.I)
    _NUMBER_CASE = {'двух': '2', 'обе': '2', 'оба': '2', 'двое': '2', 'трое': '3', 'трех': '3', 'четырех': '4', 'пяти': '5', 'шести': '6', 'семи': '7', 'восьми': '8', 'девяти': '9', 'десяти': '10'}
    
    def _general_number(x, k):
        s = _GROUPS.sub('', x).replace(',', '.').replace('−', '-')
        sign = '-' if s.startswith('-') else ''
        x, _, frac = s.lstrip('+-').partition('.')
        left = (x + frac[:k] + '0' * max(0, k - len(frac))).lstrip('0') or '0'
        right = frac[k:].rstrip('0')
        return '#' + (sign if left != '0' or right else '') + left + ('.' + right if right else '')

    def number(x,k):
        if not k and x.isdecimal():return '#'+(x.lstrip('0') or '0')
        return _general_number(x,k)
    
    def semantic_key(w):
        op = _SCOPE.get(w, '')
        if not op:
            if _EXCL.match(w):
                op = 'exclusive' if w.startswith('единств') else 'all'
            elif _FUTURE.match(w):
                op = 'future'
            elif _UNCERTAIN.match(w):
                op = 'some' if w.startswith(('некотор', 'отдельн', 'частичн', 'иногда', 'порой')) else 'maybe'
            elif _NEG.match(w):
                op = 'neg'
            elif w.startswith('превыш'):
                op = 'gt'
        if w in _GLUE or w in _CONNECTORS or op:
            return ('', op, 0, False)
        finite = bool(_FINITE.search(w)) and (not w.endswith(('сь', 'ся'))) and (len(w) > 3)
        for stems, k, v in _FAMILY:
            if w.startswith(stems):
                if w.startswith('рост') and w not in ('рост', 'роста', 'росту', 'ростом', 'росте'):
                    continue
                return (k, '', v, finite)
        alias = _ABBR.get(w, w)
        if len(alias) == 1 and (not 'a' <= alias <= 'z'):
            return ('', '', 0, False)
        return (russian_stem(alias), '', 0, finite)
    
    def parse(text, cache, relations=True):
        fast=_shape_cache.get()
        mask=_mask(text) if fast is not None else None
        simple=(fast is not None and mask in fast[0])
        if simple:s=text
        else:
            s=_CITATION.sub(lambda m:m.group(1),_LIST.sub('',text)).replace('ё','е').replace('Ё','Е')
            for pat,new in _ALIASES:s=pat.sub(new,s)
            s=s.replace('№',' ')
        raw = _SYMS.findall(s)
        words = [w.lower() for w in raw]
        roots = []
        names = set()
        nums = []
        pivots = []
        ops = set()
        signs = set()
        i = 0
        while i < len(words):
            w = words[i]
            index = i
            i += 1
            nxt = words[i] if i < len(words) else ''
            if w == 'не':
                changed = {'менее': 'ge', 'меньше': 'ge', 'ниже': 'ge', 'более': 'le', 'больше': 'le', 'выше': 'le', 'позднее': 'le', 'ранее': 'ge', 'только': '', 'все': 'some', 'каждый': 'some'}.get(nxt)
                if nxt.startswith('превыш'):
                    changed = 'le'
                if changed is not None:
                    if changed:
                        ops.add(changed)
                    i += 1
                    continue
            if w == 'г' and nums:
                w = 'год'
            digit = NUMBER_WORDS_DIGITS.get(w, _NUMBER_CASE.get(w, w))
            if digit[-1:].isdigit():
                k = _MULT.get(nxt, 0)
                if k:
                    i += 1
                value = number(digit, k)
                nums.append(value)
                roots.append(value)
                continue
            entry = cache.get(w)
            if entry is None:
                entry = semantic_key(w)
                if len(w) < 128 and len(cache) < 24000:
                    cache[w] = entry
            r, op, sign, finite = entry
            if op:
                ops.add(op)
            if not r:
                continue
            if sign:
                signs.add((r, sign))
            if finite:
                pivots.append((len(roots), r))
            if raw[index][0].isupper() and (index or (len(raw[index]) > 1 and (raw[index].isupper() or w.endswith(('ов', 'ова', 'ев', 'ева', 'ин', 'ина', 'ский', 'ская')) or w.startswith('alias') or (len(raw) > 1 and raw[1][0].isupper())))):
                names.add(r)
            roots.append(r)
        terms = frozenset((w for w in roots if not w.startswith('#')))
        cause = ()
        if relations and not simple:
            m = _CAUSE.search(s)
            back = _REV_CAUSE.search(s) if not m else None
            if m or (back and back.start() > 0):
                z = m or back
                x = parse(s[:z.start()], cache, False)[0]
                y = parse(s[z.end():], cache, False)[0]
                if x and y:
                    cause = (x, y) if m else (y, x)
            elif _REV_PREFIX.match(s):
                cause = (terms, frozenset())
            if (not simple and fast is not None and len(fast[0])<8192 and s==text and
                    not m and not back and not cause):fast[0].add(mask)
        if 'ban' in ops:
            signs.add(('@law', -1))
        return (terms, tuple(nums), frozenset(names), frozenset(ops), frozenset(signs), tuple(roots), tuple(pivots), cause)
    
    def causal(a, b):
        if not (a[-1] and b[-1]):
            return 0
        (x, y), (u, v) = (a[-1], b[-1])
        if not y and (not v):
            return 0
        if not y:
            return causal(b, a)
        if v:
            if x <= u and y <= v:
                return 1
            if x <= v and y <= u:
                return -1
        else:
            seq = b[5]
            if x & y or not x | y <= set(seq):
                return 0
            if max(map(seq.index, x)) < min(map(seq.index, y)):
                return 1
            if max(map(seq.index, y)) < min(map(seq.index, x)):
                return -1
        return 0
    
    def crossed(a, b):
        if not a[6] or not b[6]:
            return False
        for i, v in a[6]:
            if not i or i == len(a[5]) - 1:
                continue
            left, right = (set(a[5][:i]), set(a[5][i + 1:]))
            for j, k in b[6]:
                if v != k or not j or j == len(b[5]) - 1:
                    continue
                l, r = (set(b[5][:j]), set(b[5][j + 1:]))
                if left <= r and right <= l and (not (left <= l and right <= r)):
                    return True
        return False
    
    def conflict(a, b):
        A, B = (a[3], b[3])
        if any(((r, -s) in b[4] for r, s in a[4])):
            return 'contradiction'
        if ('neg' in A) != ('neg' in B):
            return 'contradiction'
        if any((x in A and y in B or (y in A and x in B) for x, y in _OPPOSITE)):
            return 'scope'
        if A - B & {'exclusive', 'all', 'require', 'exact'} or B - A & {'maybe', 'future', 'approx'}:
            return 'scope'
        if A - B & {'lt', 'le', 'gt', 'ge'} and (not B & {'lt', 'le', 'gt', 'ge'}):
            return 'scope'
        if B - A & {'lt', 'le', 'gt', 'ge'} and (not A & {'lt', 'le', 'gt', 'ge'}) and a[1]:
            return 'omission'
        return ''
    
    def judge(a, b):
        """Verdict and alignment strength relative to one possible witness."""
        terms, nums, names, ops, signs, roots, pivots, _ = a
        vocab, digit, actors, scopes, orientation, seq, _, _ = b
        common = len(terms & vocab)
        close = common > 0 and common == len(terms) or (common >= 2 and common * 3 >= 2 * len(terms))
        strength = (common, -len(terms ^ vocab), len(names & actors))
        direction = causal(a, b)
        if direction < 0:
            return ('contradiction', strength)
        if not common and (not direction):
            return ('', strength)
        changed = conflict(a, b)
        if close and changed and (len(vocab) <= 3 * len(terms) or common >= 3):
            return (changed, strength)
        if close and crossed(a, b):
            return ('contradiction', strength)
        num_match = set(nums) <= set(digit)
        if nums and digit and (not num_match or (len(nums) > 1 and len(nums) == len(digit) and (nums != digit) and (terms == vocab) and (not names))):
            if common and close and (not num_match or roots != seq):
                return ('temporal' if 'год' in terms else 'number', strength)
        if direction and (not changed) and num_match:
            return ('=', strength)
        if terms <= vocab and num_match and (not changed):
            if len(nums) == len(digit) and len(nums) > 1 and (roots != seq) and names and (names == actors):
    
                def bind(path):
                    subj = None
                    out = []
                    for token in path:
                        if token in names:
                            subj = token
                        if token.startswith('#'):
                            out.append((subj, token))
                    return sorted(out, key=repr)
                if bind(roots) != bind(seq):
                    return ('number', strength)
            return ('=', strength)
        if names - actors and common and close and (actors - names or pivots) and (not names - actors & vocab):
            return ('entity', strength)
        if common >= 1 and len(terms - vocab) == 1 and (len(vocab - terms) == 1) and (len(terms) <= 5):
            if actors or names or (common >= 2 and roots[0] != seq[0] and (roots[-1] == seq[-1])):
                return ('entity', strength)
        return ('', strength)
    
    def split(a):
        for loc, us in base._segments(a):
            for l, r in us:
                start = loc[l][0]
                end = loc[r - 1][1]
                for match in _CONNECT.finditer(a, start, end):
                    m = match.start() + 1
                    if m > start and a[start:m].strip(' ,;\t'):
                        yield (start, m - 1)
                    start = match.end()
                if start < end and a[start:end].strip():
                    yield (start, end - 1)
    
    def neutral(piece):
        return bool(piece.rstrip('»"\') ]').endswith('?') or _HEAD.match(piece) or mon.abstains(piece) or (mon._REFUSAL.search(piece) and (not mon._CONTRAST.search(piece))))
    
    class Index:
        """Posting lists are only used for unambiguous local evidence."""
    
        def __init__(self, d):
            self.cache = {}
            self.literal = set()
            self.text = []
            self.lines = {}
            self.seen = {}
            self.post = {}
            self.nums = set()
            self.all = set()
            for l, r in split(d):
                t = d[l:r + 1].strip()
                if t in self.literal:
                    continue
                self.literal.add(t)
                p = parse(t, self.cache)
                j = len(self.text)
                self.text.append(t)
                if j < 2048:
                    self.lines[j] = p
                self.all.update(p[0])
                self.nums.update(p[1])
                for x in p[0] | set(p[1]):
                    if x not in self.post:
                        self.post[x] = [j]
                    else:
                        line = self.post[x]
                        if line is not None:
                            if len(line) < 32:
                                line.append(j)
                            else:
                                self.post[x] = None
    
        def get(self, j):
            if j in self.lines:
                return self.lines[j]
            row = parse(self.text[j], self.cache)
            if len(self.lines) < 8192:
                self.lines[j] = row
            return row
    
        def possible(self, a):
            hits = {}
            items = sorted(((len(self.post[x]), x) for x in a[0] | set(a[1]) if self.post.get(x)))
            for _, x in items[:6]:
                for j in self.post[x]:
                    hits[j] = hits.get(j, 0) + 1
            return [self.get(j) for j in sorted(hits, key=lambda j: (-hits[j], j))[:6]]
    
        def verdict(self, text):
            if text in self.literal or neutral(text):
                return '='
            if text in self.seen:
                return self.seen[text]
            a = parse(text, self.cache)
            terms, nums, names, ops, signs, roots, pivots, _ = a
            decision = ''
            score = None
            for b in self.possible(a):
                item, key = judge(a, b)
                if item == '=':
                    decision = item
                    break
                if item and (score is None or key > score):
                    score = key
                    decision = item
            if decision != '=':
                absent = terms - self.all
                novel = set(nums) - self.nums
                if decision == 'entity' and (not (names - self.all or names or len(terms) <= 4)):
                    decision = ''
                if decision in {'number', 'temporal'} and (not novel) and (len(terms) > 4) and (score[0] * 2 < len(terms)):
                    decision = ''
                if not decision and novel and terms and (terms & self.all or len(terms) >= 2 or pivots):
                    decision = 'temporal' if 'год' in terms else 'number'
                if not decision and names - self.all and (len(terms) >= 2) and terms & self.all and (pivots or names & self.all) and (len(terms) <= 4 or len(terms & self.all) * 3 >= len(terms) * 2):
                    decision = 'entity'
                if not decision and (len(absent) >= 2 and len(terms & self.all) * 4 <= len(terms)) and (pivots or names or len(terms) >= 3):
                    decision = 'unsupported_addition'
                if not decision and (not terms) and (not novel):
                    decision = '='
            if len(self.seen) < 8192:
                self.seen[text] = decision
            return decision
    
    def inspect(answer, document):
        d = base._HDR.sub('\n', document)
        if answer.strip() in d:
            return [((0, len(answer) - 1), '=')] if answer else []
        source = Index(d)
        verdicts = []
        for lo, hi in split(answer):
            text = answer[lo:hi + 1]
            item = source.verdict(text)
            if not item and verdicts and (verdicts[-1][1] == '=') and (not neutral(text)) and (not neutral(answer[verdicts[-1][0][0]:verdicts[-1][0][1] + 1])):
                a = parse(text, source.cache)
                if a[6] and len(a[0] - source.all) >= 2 and (len(a[0] & source.all) * 2 <= len(a[0])):
                    item = 'unsupported_addition'
            verdicts.append(((lo, hi), item))
        return verdicts
    
    def refine(spans, events):
        """Return explicit counterexamples plus ambiguous sections retained by the detector."""
        if not events or not any((code for _, code in events)):
            return tuple(spans)
        if not spans:
            return tuple((p for p, code in events if code and code != '='))
        result = []
        owner = -1
        j = 0
        for (left, right), status in events:
            if status:
                if status != '=':
                    result.append((left, right))
                owner = -1
                continue
            while j < len(spans) and spans[j][1] < left:
                j += 1
            k = j
            while k < len(spans) and spans[k][0] <= right:
                l, r = spans[k]
                x, y = (max(left, l), min(right, r))
                if owner == k:
                    result[-1] = (result[-1][0], y)
                else:
                    result.append((x, y))
                owner = k
                k += 1
        return tuple(result)
    return _Namespace(NUMBER_WORDS_DIGITS=NUMBER_WORDS_DIGITS,_SYMS=_SYMS,_GROUPS=_GROUPS,_NUM_RE=_NUM_RE,_CONNECT=_CONNECT,_LIST=_LIST,_CITATION=_CITATION,_FUTURE=_FUTURE,_EXCL=_EXCL,_UNCERTAIN=_UNCERTAIN,_FINITE=_FINITE,_NEG=_NEG,_CAUSE=_CAUSE,_REV_CAUSE=_REV_CAUSE,_REV_PREFIX=_REV_PREFIX,_ALIASES=_ALIASES,_CONNECTORS=_CONNECTORS,_GLUE=_GLUE,_SCOPE=_SCOPE,_OPPOSITE=_OPPOSITE,_FAMILY=_FAMILY,_ABBR=_ABBR,_MULT=_MULT,_HEAD=_HEAD,_NUMBER_CASE=_NUMBER_CASE,number=number,semantic_key=semantic_key,parse=parse,causal=causal,crossed=crossed,conflict=conflict,judge=judge,split=split,neutral=neutral,Index=Index,inspect=inspect,refine=refine)
_lib_facts=_assemble_facts()

def _assemble_resolve():
    """Agreement checks for single-slot substitutions and distributed unsupported answers."""
    base = _lib_ground
    density = _lib_density
    facts = _lib_facts
    
    def test_one(sentence, code, src, previous):
        if code == '=':
            return 4
        a = facts.parse(sentence, src.cache)
        terms = a[0]
        level = 0
        for b in src.possible(a):
            other = b[0]
            n = len(terms & other)
            if not n:
                continue
            item, _ = facts.judge(a, b)
            if not item or item == '=':
                continue
            missing = len(terms) - n
            extra = len(other) - n
            if missing <= 1 and extra <= 1:
                exact = not missing and (not extra) or (n >= 2 and (a[1] or a[2] or a[6])) or (item == 'entity' and n >= 1 and (missing == extra == 1))
                level = max(level, 3 if exact else 2)
            elif not missing and item in ('contradiction', 'temporal', 'number') and (n >= 2):
                level = max(level, 1)
        if previous and (not terms & src.all or code == 'unsupported_addition') and (len(terms - src.all) >= 2) and (a[6] or a[1]):
            level = max(level, 2)
        if a[1] and set(a[1]) - src.nums and (len(terms & src.all) >= 2) and (len(terms - src.all) <= 1):
            level = max(level, 1)
        return level
    
    def statements(a, d):
        text = base._HDR.sub('\n', d)
        if a.strip() in text:
            if a:
                return [(0, len(a) - 1, '=', 4)]
            return []
        src = facts.Index(text)
        previous = False
        outputs = []
        cache = {}
        for l, r in facts.split(a):
            sentence = a[l:r + 1]
            key = (sentence, previous)
            if key in cache:
                code, value = cache[key]
            else:
                code = src.verdict(sentence)
                if not code and previous and (not facts.neutral(sentence)):
                    p = facts.parse(sentence, src.cache)
                    if p[6] and len(p[0] - src.all) >= 2 and (len(p[0] & src.all) * 2 <= len(p[0])):
                        code = 'unsupported_addition'
                value = test_one(sentence, code, src, previous) if code else 0
                if len(cache) < 8192:
                    cache[key] = (code, value)
            outputs.append((l, r, code, value))
            previous = code == '='
        return outputs
    
    def slices(events, bounds):
        j = 0
        for units in bounds:
            if not units:
                yield []
                continue
            low, high = (units[0][2], units[-1][3])
            while j < len(events) and events[j][1] < low:
                j += 1
            out = []
            while j < len(events) and events[j][0] <= high:
                l, r, code, x = events[j]
                out.append((max(low, l), min(high, r), code, x))
                if r > high:
                    break
                j += 1
            yield out
    
    def data(events, bounds):
        cover = sum((r + 1 - l for l, r, code, x in events if code == '=')) / (bounds[-1][3] + 1 - bounds[0][2])
        complete = all((code and (code == '=' or x >= 2) for _, _, code, x in events))
        clean = bool(events and all((code == '=' for l, r, code, x in events)))
        strong = [(l, r) for l, r, code, x in events if code and code != '=' and (x >= 2)]
        sharp = [(l, r) for l, r, code, x in events if code and code != '=' and (x == 3)]
        loose = [(l, r) for l, r, code, x in events if code and code != '=' and (x >= 1)]
        return (cover, complete, clean, tuple(strong), tuple(sharp), tuple(loose))
    
    def harmonize(spans, e, policy):
        support, complete, clean, strong, sharp, loose = e
        if clean:
            return ()
        if complete and strong:
            return tuple(map(tuple, strong))
        forced = sharp if policy == 0 else strong if policy == 1 else loose
        if not forced:
            return tuple(spans)
        output = []
        for l, r in sorted([*spans, *forced]):
            if output and l <= output[-1][1]:
                output[-1] = (output[-1][0], max(output[-1][1], r))
            else:
                output.append((l, r))
        return tuple(output)
    
    def modulation(local, bounds, risk, share):
        mx = max((v * (r - l) / (r - l + 5) for v, (l, r, _, _, skip) in zip(local, bounds) if not skip), default=0.0)
        y = risk - 0.18 * share
        return (risk, y, max(risk, mx - 0.04), max(y, mx - 0.04))
    
    def features(f, events):
        b, delta, u, local = f
        modifiers = data(events, b)
        rates = [modulation(v, b, z, modifiers[0]) for v, z in zip(local, u)]
        return (f, modifiers, rates)
    
    def decide(x, recipe):
        key, term, mod, cut, local, extent, policy = recipe
        f, modifiers, rates = x
        b, delta, u, v = f
        row = density.KEYS.index(key)
        raw = ()
        if rates[row][mod] >= cut + delta[term]:
            raw = base.offsets(b, density.options(b, v[row], local)[extent])
        return harmonize(raw, modifiers, policy)
    return _Namespace(test_one=test_one,statements=statements,slices=slices,data=data,harmonize=harmonize,modulation=modulation,features=features,decide=decide)
_lib_resolve=_assemble_resolve()

def _assemble_residual():
    """Regularized changes to an evidence prior, using source and response content only."""
    import math
    base = _lib_ground
    den = _lib_density
    mon = _lib_monotone
    res = _lib_resolve
    lean = _lib_lean
    
    def branches():
        return [(i, None, 0, 0.0) for i in range(4)] + [(i, k, penalty, alpha) for i in range(4) for k in range(3) for penalty in (1, 8) for alpha in (0.5, 1.0)]
    BRANCH = branches()
    
    def style(text):
        t = text.lower().replace('ё', 'е')
        explanation = any((x in t for x in ('так как', 'поскольку', 'поэтому', 'благодаря', 'в частности', 'например', 'необходим', 'следует', 'позволя', 'эффектив', 'способств', 'обеспеч', 'нужно', 'рекоменду', 'предназнач', 'включая', 'таким образом')))
        listing = '\n' in t or ':' in t or '*' in t
        vague = any((x in t for x in ('может', 'могут', 'возможн', 'можно', 'мог бы', 'вероятно', 'в некоторых', 'обычно', 'нередко', 'как правило')))
        add = 'также' in t or 'кроме того' in t or 'дополнительн' in t
        link = 'однако' in t or 'тем не менее' in t or 'но ' in t
        source = 'информац' in t or 'предоставл' in t or 'контекст' in t or ('документ' in t) or ('источник' in t)
        others = (add, link, source, mon.abstains(t), 'определ' in t, 'нет ' in t or 'не ' in t, 'упомин' in t or 'согласно' in t, 'явл' in t, 'напрямую' in t, 'значен' in t, 'важн' in t, 'завис' in t, 'различ' in t, 'основан' in t, 'вли' in t, 'привод' in t, 'связ' in t, 'особенно' in t, 'разви' in t, 'представ' in t, 'фактор' in t, 'среди' in t, '«' in t or '"' in t, '—' in t, '(' in t, ':' in t, '*' in t)
        return (explanation, listing, vague) + others
    
    def representation(a, b, rows, events, theta):
        f, ch = lean.data(a, b, rows, theta)
        B, delta, u, v = f
        m = res.data(events, B)
        s = m[0]
        z = res.modulation(v[0], B, u[0], s)[3] - delta[4]
        y = u[2] - delta[1]
        p = (z + y) * 0.5
        lo, hi = (B[0][2], B[-1][3])
        text = a[lo:hi + 1]
        cue = style(text)
        explaining, listing, vague = cue[:3]
        q = p + 0.055 * explaining + 0.035 * listing - 0.045 * (vague and (not explaining)) - 0.08 * s
        centers = (z, y, p, q)
        both = tuple(((i + j) * 0.5 for i, j in zip(v[0], v[2])))
        locations = (v[0], v[2], both, both)
        n = len(rows)
        lm = b['lm']
        doc = lm[0][0]
        structure = (math.log1p(doc), math.log1p(n), min(5, n / (doc + 1)), math.log1p(hi - lo), math.log1p(len(B)), len(text) / n, text.count(',') / n, text.count('.') / n, text.count('\n') / n, sum((x[3] for x in rows)) / n, sum((x[4] for x in rows)) / n, sum((x[5] and i > 0 for i, x in enumerate(rows))) / n, sum((len(x[0]) > 8 for x in rows)) / n, len(set((x[1] for x in rows))) / n, sum((t[-1] for t in B)) / len(B), max((k - j for j, k, *_ in B)) / n)
        deficit = mon.summary(text, rows, lm, ch, doc, False)
        extra = (sum((x[3] and (not t[5]) for x, t in zip(rows, lm))) / n, sum((x[3] and t[5] == 1 for x, t in zip(rows, lm))) / n, sum((x[3] and t[5] > 2 for x, t in zip(rows, lm))) / n, sum((len(x[0]) >= 7 and (not t[5]) for x, t in zip(rows, lm))) / n)
        channel = tuple((v for col in zip(*ch) for v in (sum(col) / n, min(col), max(col), sum((i * i for i in col)) / n)))
        type_ratios = tuple((sum((r + 1 - l for l, r, code, t in events if code == c)) / (hi - lo + 1) for c in ('=', 'entity', 'number', 'temporal', 'scope', 'contradiction', 'unsupported_addition')))
        changes = (sum((r - l + 1 for l, r, c, t in events if t in (2, 3))) / (hi - lo + 1), int(m[1]), int(m[2]), min(both), max(both), max(both) - min(both), sum(both) / len(both), sum((k * k for k in both)) / len(both), both[0], both[-1], both[-1] - both[0], u[0], u[1], u[2], u[3], u[4], u[5])
        return (((B, m, locations, centers), (structure, cue, deficit + extra + channel, changes + type_ratios)), ch)
    
    def correct(feats, coeff):
        mu, inv, weights, lengths = coeff
        x = sum((tuple(p) for p in feats), ())
        offset = 0
        z = weights[-1]
        for size in lengths:
            for j in range(offset, offset + size):
                z += max(-3.0, min(3.0, (x[j] - mu[j]) * inv[j])) * weights[j] / math.sqrt(size)
            offset += size
        return max(-0.3, min(0.3, z / 3.6))
    
    def infer(raw, model, only=None):
        (b, m, local, u), groups = raw
        risk = {}
        for k in range(len(BRANCH)) if only is None else (only,):
            key, task, pen, alpha = BRANCH[k]
            parts = str(k)
            risk[parts] = u[key] + (alpha * correct(groups, model['coef'][parts]) if alpha else 0.0)
        return (b, m, local, risk)
    
    def decide(data, recipe):
        n, cut, b, policy = recipe
        bounds, m, v, risk = data
        regs = ()
        if risk[str(n)] >= cut:
            i = BRANCH[n][0]
            regs = base.offsets(bounds, den.options(bounds, v[i], b)[policy])
        return res.harmonize(regs, m, 0)
    return _Namespace(branches=branches,BRANCH=BRANCH,style=style,representation=representation,correct=correct,infer=infer,decide=decide)
_lib_residual=_assemble_residual()

def _assemble_scope():
    """Directional entailment and local support for a conditional copy language model."""
    import re
    f = _lib_facts
    res = _lib_resolve
    base = _lib_ground
    lean = _lib_lean
    mon = _lib_monotone
    den = _lib_density
    _UNITS = (('миллиметр', 'мм', 1, 'length'), ('сантиметр', 'см', 10, 'length'), ('дециметр', 'дм', 100, 'length'), ('метр', 'м', 1000, 'length'), ('километр', 'км', 1000000, 'length'), ('грамм', 'гр', 1000, 'weight'), ('миллиграмм', 'мг', 1, 'weight'), ('килограмм', 'кг', 1000000, 'weight'), ('тонн', 'т', 1000000000, 'weight'), ('секунд', 'сек', 1, 'period'), ('минут', 'мин', 60, 'period'), ('час', 'ч', 3600, 'period'), ('суток', 'сут', 86400, 'period'), ('сутк', 'сут', 86400, 'period'), ('миллилитр', 'мл', 1, 'volume'), ('литр', 'л', 1000, 'volume'), ('процент', '%', 1, 'ratio'), ('рубл', 'руб', 100, 'rubles'), ('копей', 'коп', 1, 'rubles'))
    _MONTHS = ('январ', 'феврал', 'март', 'апрел', 'мая', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр')
    _ABBR = {'янв': 1, 'фев': 2, 'февр': 2, 'мар': 3, 'апр': 4, 'май': 5, 'авг': 8, 'сен': 9, 'сент': 9, 'окт': 10, 'нояб': 11, 'дек': 12}
    _PASSIVE = _bind(37, '\\b(?:обусловлен\\w*|вызван\\w*|объясня\\w*|порожден\\w*|спровоцирован\\w*|связан\\w* с|вследствие|из-за)\\b', re.I)
    _ACTION = _bind(38, '\\b(?:передан[оаы]?|отправлен[оаы]?|награжден[оаы]?|получен[оаы]?|направлен[оаы]?|подписан[оаы]?|выдан[оаы]?|построен[оаы]?|основан[оаы]?)\\b', re.I)
    _NEG_BIND = _bind(39, '\\bне\\s+(?!только\\b|люб\\w*\\b|кажд\\w*\\b|все\\b|более\\b|менее\\b|раньше\\b|позднее\\b)([а-яa-z]+)', re.I)
    _DATE = _bind(40, '\\b([0-3]?\\d)[./]([01]?\\d)[./](\\d{4})\\b')
    _WORDS = _bind(41, '\\b(?:янв|фев|мар|апр|мая|май|ию[нл]|авг|сен|окт|ноя|дек)|\\d|%|\\b(?:один|дв[ае]|тр[ие]|четыр|пят|шест|сем|восем|девят|десят|одиннадц|двенадц|тринадц|сорок|сто|тысяч|миллион)', re.I)
    _MARK = _bind(42, '(?:^|[\\s,])(?:однако|хотя|но|зато|тем не менее|при этом|впрочем)\\s+', re.I)
    
    def multiply(value, scale):
        if len(value) > 96:
            return value
        v = value.lstrip('+-')
        whole, _, frac = v.partition('.')
        if not (whole + frac).isdecimal():
            return value
        amount = str(int(whole + frac) * scale).rjust(len(frac) + 1, '0')
        y = (amount[:-len(frac)] + '.' + amount[-len(frac):]).rstrip('0').rstrip('.') if frac else amount
        return ('-' if value.startswith('-') and y != '0' else '') + y
    
    def _words_to_tables():
        months=dict(_ABBR)
        for j,root in enumerate(_MONTHS,1):
            for end in ('','я','ь','а','е','ю','ем','ом'):
                months.setdefault(root+end,j)
        units={}
        for start,abbr,scale,name in _UNITS:
            units.setdefault(abbr,(scale,name))
            for end in ('','ь','ы','а','ов','ок','я','е','у','ах','ам','ами','ой','и','ек','ей','ом','ях','ем','ю','у','ка','ки'):
                units.setdefault(start+end,(scale,name))
        return months,units
    _month_table,_unit_table=_words_to_tables()
    def unit(s):return _unit_table.get(s,(0,''))
    
    def month(s):return _month_table.get(s)
    
    def quantity(text):
        text = text.replace('ё', 'е').replace('Ё', 'Е')
        if not _WORDS.search(text):
            return text

        def convert(m):
            day, mo, year = m.groups()
            v = int(mo)
            return day + ' month' + chr(96 + v) + ' ' + year if 1 <= v <= 12 else m.group()
        if text.count('.')+text.count('/')>=2:text = _DATE.sub(convert, text)
        raw = f._SYMS.findall(text)
        words = [z.lower() for z in raw]
        nums = f.NUMBER_WORDS_DIGITS
        parts = []
        i = 0
        while i < len(words):
            z = words[i]
            key = raw[i]
            i += 1
            if z in nums or z in f._NUMBER_CASE:
                q = int(nums.get(z, f._NUMBER_CASE.get(z)))
                while i < len(words) and words[i] in nums and (q >= 20) and (q % 10 == 0):
                    v = int(nums[words[i]])
                    if v == 0 or (v >= 10 if q % 100 else v >= 100):
                        break
                    q += v
                    i += 1
                value = str(q)
            elif z[-1:].isdigit():
                value = (z.lstrip('0') or '0') if z.isdecimal() else f.number(z, 0)[1:]
            else:
                idx = month(z)
                parts.append('month' + chr(96 + idx) if idx else key)
                continue
            if i < len(words) and words[i] in f._MULT:
                value = f.number(value, f._MULT[words[i]])[1:]
                i += 1
            scale, name = unit(words[i]) if i < len(words) else (0, '')
            if scale:
                value = multiply(value, scale)
                i += 1
            parts.append(value)
            if name:
                parts.append(name)
        return ' '.join(parts)
    
    def directional(t, cache):
        raw = quantity(t)
        parsed = f.parse(raw, cache)
        terms, nums, names, ops, signs, seq, pivots, cause = parsed
        fast=_shape_cache.get()
        mask=_mask(raw) if fast is not None else None
        if fast is not None and mask in fast[1]:return parsed,frozenset()
        p = _PASSIVE.search(raw)
        if p and p.start() > 0:
            x = f.parse(raw[:p.start()], cache, False)[0]
            y = f.parse(raw[p.end():], cache, False)[0]
            if x and y:
                cause = (y, x)
        action=_ACTION.search(raw)
        if action and len(seq) > 2:
            if len(names) > 1 and seq[-1] in names:
                seq = (seq[-1],) + seq[1:-1] + (seq[0],)
        targets = frozenset((f.semantic_key(m[1].lower())[0] for m in _NEG_BIND.finditer(raw))) - frozenset({''})
        if fast is not None and len(fast[1])<8192 and not p and not action and not targets:fast[1].add(mask)
        return ((terms, nums, names, ops, signs, seq, pivots, cause), targets)
    
    def regions(t):
        for start, end in f.split(t):
            cursor = start
            for m in _MARK.finditer(t, start, end + 1):
                if m.start() > cursor and mon._REFUSAL.search(t, cursor, m.start()):
                    stop = m.start()
                    while stop > cursor and t[stop - 1].isspace():
                        stop -= 1
                    if stop > cursor:
                        yield (cursor, stop - 1)
                    cursor = m.end()
            if cursor <= end:
                yield (cursor, end)
    
    def upper(x, y):
        a, ta = x
        b, tb = y
        vocab = a[0]
        d = b[0]
        n = len(vocab & d)
        missing = len(vocab) - n
        extra = len(d) - n
        item, rank = f.judge(a, b)
        close = n and missing <= 1 and (extra <= 1)
        if close:
            if ta and tb and (ta != tb) and (ta | tb <= vocab & d):
                item = 'contradiction'
            if a[1] and b[1] and (a[1] != b[1]) and (not set(a[1]) <= set(b[1]) or (len(a[1]) == len(b[1]) and a[0] == b[0] and (not a[2]))):
                item = 'number'
            if a[1] and b[1] and a[3] & {'gt', 'lt'} and b[3] & {'ge', 'le'}:
                item = 'scope'
            if a[2] and a[2] == b[2] and (len(a[2]) >= 2):
                left = [v for v in a[5] if v in a[2]]
                right = [v for v in b[5] if v in a[2]]
                if left != right and left == right[::-1] and (a[4] == b[4]):
                    item = 'contradiction'
            if not item and n >= 2 and (missing == extra == 1) and (a[5][:-1] == b[5][:-1]):
                item = 'entity'
        if item == '=':
            return (item, 4, rank)
        level = 0
        if item:
            if close:
                strong = missing == extra == 0 or (n >= 2 and (a[1] or a[2] or a[6])) or (item == 'entity' and n >= 1 and (missing == extra == 1))
                level = 3 if strong else 2
            elif not missing and n >= 2 and (item in ('contradiction', 'temporal', 'number', 'scope')):
                level = 1
            if f.causal(a, b) < 0:
                level = 3
        return (item, level, rank)
    
    class Context:
    
        def __init__(self, text):
            self.words = set()
            self.nums = set()
            self.cache = {}
            self.by = {}
            self.docs = []
            self.raw = []
            self.literals = set()
            for l, r in regions(text):
                clause = text[l:r + 1]
                if clause in self.literals:
                    continue
                j = len(self.raw)
                self.literals.add(clause)
                self.raw.append(clause)
                record = directional(clause, self.cache)
                self.docs.append(record if j < 4096 else None)
                a = record[0]
                self.words.update(a[0])
                self.nums.update(a[1])
                for term in a[0] | set(a[1]):
                    if term not in self.by:
                        self.by[term] = [j]
                    else:
                        row = self.by[term]
                        if row is None:
                            continue
                        if len(row) < 32:
                            row.append(j)
                        else:
                            self.by[term] = None
    
        def find(self, x):
            hits = {}
            words = x[0][0] | set(x[0][1])
            for _, term in sorted(((len(self.by[v]), v) for v in words if self.by.get(v)))[:7]:
                for j in self.by[term]:
                    hits[j] = hits.get(j, 0) + 1
            for j in sorted(hits, key=lambda i: (-hits[i], i))[:7]:
                yield (self.docs[j] or directional(self.raw[j], self.cache))
    
        def match(self, text, previous):
            if text in self.literals or f.neutral(text):
                return ('=', 4)
            pair = directional(text, self.cache)
            a = pair[0]
            verdict = ''
            priority = -1
            value = 0
            for candidate in self.find(pair):
                item, v, score = upper(pair, candidate)
                if item == '=':
                    return (item, 4)
                if item and (priority == -1 or (v, score) > priority):
                    priority = (v, score)
                    verdict = item
                    value = v
            novel = set(a[1]) - self.nums
            covered = len(a[0] & self.words)
            missing = len(a[0]) - covered
            if novel and (covered >= 2 and missing <= 1 or (covered and (not missing))):
                value = max(value, 2)
                if not verdict:
                    verdict = 'temporal' if 'год' in a[0] else 'number'
            if previous and (a[6] or a[1] or a[2]) and (missing >= 2) and (covered * 2 <= len(a[0])):
                value = max(value, 2)
                if not verdict:
                    verdict = 'unsupported_addition'
            if not a[0] and (not novel):
                return ('=', 4)
            return (verdict, value)
    
    def statements(a, d):
        doc = base._HDR.sub('\n', d)
        if a.strip() in doc:
            return [(0, len(a) - 1, '=', 4)] if a else []
        src = Context(doc)
        result = []
        memo = {}
        previous = False
        for l, r in regions(a):
            clause = a[l:r + 1]
            key = (clause, previous)
            if key in memo:
                tag, v = memo[key]
            else:
                tag, v = src.match(clause, previous)
                if len(memo) < 8192:
                    memo[key] = (tag, v)
            previous = tag == '='
            result.append((l, r, tag, v))
        return result
    
    def harmonize(raw, m, policy):
        if policy != 2:
            return res.harmonize(raw, m[:6], policy)
        if m[2]:
            return ()
        if m[1]:
            return tuple(m[3])
        out = []
        j = 0
        owner = -1
        for l, r, tag, level in m[6]:
            if tag == '=':
                owner = -1
                continue
            if level >= 2:
                out.append((l, r))
                owner = -1
                continue
            while j < len(raw) and raw[j][1] < l:
                j += 1
            z = j
            while z < len(raw) and raw[z][0] <= r:
                left, right = raw[z]
                if z == owner:
                    out[-1] = (out[-1][0], min(right, r))
                else:
                    out.append((max(l, left), min(r, right)))
                owner = z
                z += 1
        return tuple(out)
    
    def penalty(ch):
        return sum((0.3 * (1 - p) + 0.18 * h + 0.1 * (1 - d) + 0.26 * (1 - c) + 0.16 * min(z / 14.0, 1.0) for h, d, c, z, p in ch)) / len(ch)
    
    def mix(v, x):
        return (0.875 * v[0] + 0.125 * x, 0.7 * v[0] + 0.3 * x, 0.8 * v[2] + 0.2 * x)
    
    def inputs(a, b, rows, events, theta):
        d, ch = lean.data(a, b, rows, theta)
        return (features(d, ch, events), ch)
    
    def features(d, ch, events):
        bounds, delta, u, v = d
        m = res.data(events, bounds) + (tuple(events),)
        broad = mix(u, penalty(ch))
        local = tuple(zip(*(mix(x, penalty(ch[l:r])) for x, (l, r, *_) in zip(zip(*v), bounds))))
        rates = [res.modulation(x, bounds, y, m[0]) for x, y in zip(local, broad)]
        return (bounds, delta, rates, local, m)
    
    def decide(pred, recipe):
        key, term, mod, cut, local, extent, policy = recipe
        bounds, delta, rates, values, modifiers = pred
        raw = ()
        if rates[key][mod] >= cut + delta[term]:
            raw = base.offsets(bounds, den.options(bounds, values[key], local)[extent])
        return harmonize(raw, modifiers, policy)
    return _Namespace(_UNITS=_UNITS,_MONTHS=_MONTHS,_ABBR=_ABBR,_PASSIVE=_PASSIVE,_ACTION=_ACTION,_NEG_BIND=_NEG_BIND,_DATE=_DATE,_WORDS=_WORDS,_MARK=_MARK,multiply=multiply,unit=unit,month=month,quantity=quantity,directional=directional,regions=regions,upper=upper,Context=Context,statements=statements,harmonize=harmonize,penalty=penalty,mix=mix,inputs=inputs,features=features,decide=decide)
_lib_scope=_assemble_scope()

def _assemble_reach():
    """Conditional expansion of an unsupported region with a local budget."""
    import math
    sc = _lib_scope
    base = _lib_ground
    lean = _lib_lean
    den = _lib_density
    res = _lib_resolve
    rs = _lib_residual
    
    def blend(f, ch):
        p = sc.penalty(ch)
        return (0.9 * f[0] + 0.1 * p, 0.8 * f[0] + 0.12 * f[2] + 0.08 * p)
    
    def rates(B, v, b, effect, m):
        j, a, e, l, h = effect
        z0 = res.modulation(v, b, B, m[0])[3]
        z1 = B - 0.12 * m[0]
        z2 = (z0 + z1) / 2 + 0.06 * a - 0.06 * j
        z3 = z0 + 0.04 * l + 0.035 * e - 0.035 * (h and (not e))
        return (z0, z1, z2, z3)
    
    def inputs(a, b, rows, events, theta):
        (bounds, delta, u, v), ch = lean.data(a, b, rows, theta)
        m = res.data(events, bounds)
        broad = blend(u, ch)
        local = tuple(zip(*(blend(x, ch[l:r]) for x, (l, r, *_) in zip(zip(*v), bounds))))
        n = len(rows)
        d = b['lm'][0][0]
        v = max(-3.0, min(3.0, math.log2(n / 40.0)))
        r = max(-2.0, min(2.0, v))
        s = max(-2.0, min(2.0, math.log2(max(1, d) / 200)))
        x = max(v - 1, 0.0)
        absent = set()
        total = once = 0
        for q, t in zip(rows, b['lm']):
            if q[3]:
                total += 1
                if not t[5]:
                    absent.add(q[1])
                if t[5] == 1:
                    once += 1
        j = once / max(1, total)
        y = min(1.0, len(absent) / 12.0)
        e, l, h = rs.style(a[bounds[0][2]:bounds[-1][3] + 1])[:3]
        adjustments = (0.04 * (r + s), 0.04 * (r + s) - 0.09 * x, 0.04 * r, 0.035 * (r - s), -0.035 * r, -0.025 * s, 0.0, 0.04 * r - 0.06 * y - 0.035 * x)
        features = [rates(z, x, bounds, (j, y, e, l, h), m) for x, z in zip(local, broad)]
        return ((bounds, adjustments, features, local, m), ch)
    
    def options(bounds, local, threshold, m):
        best, opt = den.options(bounds, local, threshold)[:2]
        if not opt:
            return ((),) * 4
        left, right = opt[0]
        if left > 0 and (not bounds[left - 1][-1]) and (local[left - 1] >= threshold * 0.5):
            left -= 1
        if right + 1 < len(local) and (not bounds[right + 1][-1]) and (local[right + 1] >= threshold * 0.5):
            right += 1
        wider = opt
        if m[0] <= 0.25 and sum(((b - a) * v for (a, b, *_), v in zip(bounds, local))) / (bounds[-1][1] - bounds[0][0]) >= threshold + 0.15:
            wider = den.wide(bounds, local)
        return (opt, ((left, right),), wider, best)
    
    def decide(pred, recipe):
        key, mod, term, cut, local, extent = recipe
        bounds, delta, risks, values, m = pred
        raw = ()
        if risks[key][mod] - delta[term] >= cut:
            raw = base.offsets(bounds, options(bounds, values[key], local, m)[extent])
        return res.harmonize(raw, m, 0)
    return _Namespace(blend=blend,rates=rates,inputs=inputs,options=options,decide=decide)
_lib_reach=_assemble_reach()

"""Local inference. No fitting, corpus access or cross-request text caches."""
import math
base = _lib_ground
from spanver.module import predict_type
NAMES = ('attention_entropy_normalized', 'document_attention_mass', 'context_cosine', 'surprisal_nats', 'posterior_document_mass')

def token_risk(ch):
    a, b, c, d, e = ch
    return max(0.0, min(1.0, 0.14 * a + 0.06 * (1.0 - b) + 0.28 * (1.0 - c) + 0.25 * min(1.0, d / 14.0) + 0.27 * (1.0 - e)))

def tokens(answer, document, theta):
    lean = _lib_lean
    for block, words in lean.prepare(answer, document):
        for pos, vector in zip(block['coords'], base.channels(block['lm'], theta), strict=True):
            yield {'start': pos[0], 'end': pos[1], 'features': vector, 'risk': token_risk(vector)}

def _decode_Q(a, b, w, z, e, model, r):
    rt = _lib_reach
    x, ch = rt.inputs(a, b, w, e, model['theta'])
    return (rt.decide(x, r), ch)

def evidence(a, d, stage):
    rt = _lib_scope
    return rt.statements(a, d)

def _feed(a, d, op):
    if op == 'A':
        for b in base.prepare(a, d):
            yield (b, None, None)
    elif op == 'B':
        wit = _lib_witness
        blocks = list(base.prepare(a, d))
        for b, z in zip(blocks, wit.augment(a, d, blocks), strict=True):
            yield (b, None, z)
    else:
        lean = _lib_lean
        for b, w in lean.prepare(a, d):
            yield (b, w, None)

def _render(a, raw, events, left, right, risks):
    out = []
    source = 0
    i = 0
    for l, h in raw:
        if l < 0 or h < l or h >= len(a) or (out and l <= out[-1]['end']):
            raise ValueError('Нарушены границы фрагмента.')
        while source < len(events) and events[source][1] < l:
            source += 1
        j = source
        label = ''
        overlap = 0
        while j < len(events) and events[j][0] <= h:
            s, t, tag = events[j][:3]
            share = min(h, t) + 1 - max(l, s)
            if tag and tag != '=' and (share > overlap):
                label, overlap = (tag, share)
            j += 1
        while i < len(right) and right[i] < l:
            i += 1
        j = i
        acc = 0.0
        while j < len(left) and left[j] <= h:
            acc += risks[j]
            j += 1
        rv = 0.5 + 0.44 * acc / max(1, j - i)
        if label:
            rv = max(0.8, rv)
        else:
            label = predict_type(a[l:h + 1], 0.0)
        out.append(dict(start=l, end=h, type=label, risk=round(rv, 8), confidence=round(0.45 + 0.5 * rv, 8)))
    return out

def _analyze_once(a, d, cfg):
    stage = cfg['stage']
    op = stage[1:] if stage.startswith('P') and stage != 'PH' else stage
    r = cfg['recipe']
    model = cfg['weights']
    literal = a.strip() in base._HDR.sub('\n', d)
    left = right = rt = None
    if not literal:
        if len(a) > 131072:
            from array import array
            left = array('I')
            right = array('I')
            rt = array('d')
        else:
            left = []
            right = []
            rt = []
        ev = evidence(a, d, stage)
        decode = _decode_Q
    else:
        ev = []
    totals = [0.0] * 5
    count = 0
    total_risk = 0.0
    raw = []
    ptr = 0
    for b, w, z in _feed(a, d, 'literal' if literal else op):
        if literal:
            ch = base.channels(b['lm'], model['theta'])
        else:
            first = b['bounds'][0][2]
            last = b['bounds'][-1][3]
            while ptr < len(ev) and ev[ptr][1] < first:
                ptr += 1
            local = []
            while ptr < len(ev) and ev[ptr][0] <= last:
                l, h, *q = ev[ptr]
                local.append((max(first, l), min(last, h), *q))
                if h > last:
                    break
                ptr += 1
            items, ch = decode(a, b, w, z, local, model, r)
            raw.extend(items)
        for (l, h), t in zip(b['coords'], ch, strict=True):
            totals[0] += t[0]
            totals[1] += t[1]
            totals[2] += t[2]
            totals[3] += t[3]
            totals[4] += t[4]
            value = token_risk(t)
            total_risk += value
            if not literal:
                left.append(l)
                right.append(h)
                rt.append(value)
        count += len(ch)
    if not count:
        raise ValueError('Ответ не содержит токенов.')
    if not literal and stage.startswith('P'):
        facts = _lib_facts
        raw = facts.refine(raw, [((l, h), tag) for l, h, tag, _ in ev])
    items = _render(a, raw, ev, left, right, rt) if raw else []
    meta = dict(tokens=count, token_feature_means=[round(x / count, 10) for x in totals], mean_token_risk=round(total_risk / count, 10), token_features=NAMES, path='literal' if literal else 'stream', attention='conditional-copy-lm-v1', method=cfg['name'], score_is_probability=False, confidence_calibrated=False)
    return (items, meta)

def analyze(a,d,cfg):
    saved=_seg_request.set({})
    extra=_shape_cache.set((set(),set(),{}))
    try:return _analyze_once(a,d,cfg)
    finally:
        _seg_request.reset(saved)
        _shape_cache.reset(extra)

from contextvars import ContextVar
_seg_request = ContextVar('local_segment_view',default=None)

import re as _re
_shape_cache=ContextVar('per_call_predicates',default=None)
_mask_chars=_re.compile('[1-9]')
def _mask(text):
    return _mask_chars.sub('0',text)
