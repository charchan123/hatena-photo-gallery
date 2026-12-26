package jp.kinoko.avd

import java.io.*
import java.security.*
import java.security.spec.X509EncodedKeySpec
import jp.kinoko.hybrid.Store

// Test APK only. No file picker, location input, route parameter or live store slot.
// Reuse the preview's own authenticated envelope with an independent domain identifier.
internal fun syntheticEnvelope(c:android.content.Context) {
    check(c.packageName=="jp.kinoko.hybrid.lab03")
    val ks=KeyStore.getInstance("AndroidKeyStore").apply{load(null)}
    val alias="kinoko.demo.022"
    val pub=KeyFactory.getInstance("RSA").generatePublic(X509EncodedKeySpec(ks.getCertificate(alias).publicKey.encoded))
    val key=ks.getKey(alias,null) as PrivateKey
    val store=Store(c.cacheDir,pub)
    val seal=Store::class.java.getDeclaredMethod("seal",ByteArray::class.java,File::class.java,ByteArray::class.java).apply{isAccessible=true}
    val decrypt=Store::class.java.getDeclaredMethod("decrypt",File::class.java,PrivateKey::class.java,ByteArray::class.java,java.lang.Long.TYPE).apply{isAccessible=true}
    val aad="LAB03/fixture-only/1".toByteArray()
    val files=(0..1).map { File(c.cacheDir,"generated-only-$it") }
    fun generated(size:Int):ByteArray {
        val b=ByteArrayOutputStream()
        DataOutputStream(b).use { out ->
            out.writeUTF("synthetic-only");out.writeInt(1);out.writeInt(size)
            repeat(size) { i ->
                val measured=5000L*i
                out.writeLong(measured);out.writeLong(measured+if(i in 20..55)(56-i)*5000L else 0)
                out.writeLong(1700000000000L+measured)
                out.writeDouble(0.002);out.writeDouble(0.001+i*0.00001)
                out.writeFloat(5f);out.writeDouble(800.0+i)
                out.writeInt(if(i<90)1 else 2);out.writeBoolean(i==10||i==60)
            }
        }
        return b.toByteArray()
    }
    fun read(i:Int,context:ByteArray=aad)=decrypt.invoke(store,files[i],key,context,1048576L) as ByteArray
    try {
        for(i in files.indices) {
            val source=generated(117+i*3)
            seal.invoke(store,source,files[i],aad)
            check(read(i).contentEquals(source))
            check(!files[i].readBytes().contentEquals(source))
        }
        check(runCatching { read(1,"wrong-domain".toByteArray()) }.isFailure)
        RandomAccessFile(files[1],"rw").use { it.setLength(it.length()-1) }
        check(runCatching { read(1) }.isFailure)
        check(read(0).contentEquals(generated(117)))
        val low=Store(c.cacheDir,pub){0L}
        check(runCatching {seal.invoke(low,generated(120),files[0],aad)}.isFailure)
        check(read(0).contentEquals(generated(117)))
    } finally {files.forEach { if(it.exists())check(it.delete()) }}
}
