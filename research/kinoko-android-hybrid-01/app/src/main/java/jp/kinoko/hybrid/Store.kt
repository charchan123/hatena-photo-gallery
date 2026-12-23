package jp.kinoko.hybrid

import java.io.*
import java.nio.file.*
import java.security.*
import javax.crypto.*
import javax.crypto.spec.*
import java.security.spec.MGF1ParameterSpec

// A fresh content key per generation. Public key is sufficient to commit.
class Store(private val dir:File, private val publicKey:PublicKey, private val free:()->Long={ dir.usableSpace }) {
    private val aad="jp.kinoko.hybrid.preview02/demo/2".toByteArray()
    private fun wrapCipher(mode:Int,key:Key) = Cipher.getInstance("RSA/ECB/OAEPWithSHA-256AndMGF1Padding").apply {
        init(mode,key,OAEPParameterSpec("SHA-256","MGF1",MGF1ParameterSpec.SHA1,PSource.PSpecified.DEFAULT))
    }
    private fun slot(n:Int)=File(dir,"demo$n.bin")
    private var previous=-1
    private var revision=0L
    private var last:Demo?=null
    fun save(d:Demo) {
        if (last==d) return
        require(d.rows.size<=50000 && d.elapsed>=0)
        val next=if(previous==0) 1 else 0
        val rev=revision+1
        val bytes=ByteArrayOutputStream()
        DataOutputStream(bytes).use { out ->
            out.writeLong(rev); out.writeUTF(d.id); out.writeLong(d.elapsed); out.writeBoolean(d.faults); out.writeInt(d.rows.size)
            d.rows.forEach { out.writeLong(it.elapsed); out.writeLong(it.utc); out.writeByte(it.kind) }
        }
        val key=KeyGenerator.getInstance("AES").apply { init(256) }.generateKey()
        val rsa=wrapCipher(Cipher.ENCRYPT_MODE,publicKey).doFinal(key.encoded)
        val gcm=Cipher.getInstance("AES/GCM/NoPadding")
        gcm.init(Cipher.ENCRYPT_MODE,key)
        check(rsa.size==256 && gcm.iv.size==12)
        gcm.updateAAD(aad)
        val packet=rsa+gcm.iv+gcm.doFinal(bytes.toByteArray())
        check(free()>packet.size+1024*1024)
        val tmp=File(dir,".demo-new")
        try {
            FileOutputStream(tmp).use { it.write(packet); it.fd.sync() }
            Files.move(tmp.toPath(),slot(next).toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING)
        } finally { tmp.delete() }
        last=d; previous=next; revision=rev
    }
    private fun open(file:File, key:PrivateKey):Pair<Long,Demo> {
        require(file.length() in 284..1048576)
        val packet=file.readBytes()
        val raw=wrapCipher(Cipher.DECRYPT_MODE,key).doFinal(packet,0,256)
        val gcm=Cipher.getInstance("AES/GCM/NoPadding")
        gcm.init(Cipher.DECRYPT_MODE,SecretKeySpec(raw,"AES"),GCMParameterSpec(128,packet,256,12))
        raw.fill(0)
        gcm.updateAAD(aad)
        val stream=DataInputStream(gcm.doFinal(packet,268,packet.size-268).inputStream())
        val rev=stream.readLong()
        val id=stream.readUTF()
        val elapsed=stream.readLong()
        val faults=stream.readBoolean()
        val count=stream.readInt()
        require(rev>0 && count in 0..50000 && elapsed>=0)
        var time=0L
        val rows=List(count) {
            val r=Row(stream.readLong(),stream.readLong(),stream.readUnsignedByte())
            require(r.elapsed in time..elapsed && r.kind in 0..4)
            time=r.elapsed
            r
        }
        require(stream.read()==-1)
        return rev to Demo(id,elapsed,rows,faults)
    }
    fun read(key:PrivateKey):Pair<Demo,Boolean> {
        val files=(0..1).filter { slot(it).isFile }
        val valid=files.mapNotNull { n -> runCatching { n to open(slot(n),key) }.getOrNull() }
        val best=valid.maxByOrNull { it.second.first } ?: error("復元不可")
        previous=best.first; revision=best.second.first; last=best.second.second
        return best.second.second to (valid.size!=files.size)
    }
}
