package jp.kinoko.hybrid

import java.io.*
import java.nio.file.*
import java.security.*
import javax.crypto.*
import javax.crypto.spec.*
import java.security.spec.MGF1ParameterSpec

// A fresh content key per generation. Public key is sufficient to commit.
class Store(private val dir:File, private val publicKey:PublicKey, private val free:()->Long={ dir.usableSpace }) {
    private val aad="jp.kinoko.hybrid.preview022/demo/2".toByteArray()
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
            out.writeLong(-3L); out.writeLong(rev); out.writeUTF(d.id); out.writeLong(d.elapsed); out.writeBoolean(d.faults); out.writeInt(d.rows.size)
            d.rows.forEach { out.writeLong(it.elapsed); out.writeLong(it.utc); out.writeByte(it.kind) }
        }
        seal(bytes.toByteArray(),slot(next),aad)
        last=d; previous=next; revision=rev
    }
    private fun seal(plain:ByteArray,target:File,aad:ByteArray) {
        val key=KeyGenerator.getInstance("AES").apply { init(256) }.generateKey()
        val rsa=wrapCipher(Cipher.ENCRYPT_MODE,publicKey).doFinal(key.encoded)
        val gcm=Cipher.getInstance("AES/GCM/NoPadding")
        gcm.init(Cipher.ENCRYPT_MODE,key)
        check(rsa.size==256 && gcm.iv.size==12)
        gcm.updateAAD(aad)
        val packet=rsa+gcm.iv+gcm.doFinal(plain)
        check(free()>packet.size+1024*1024)
        val tmp=File(dir,".${target.name}-new")
        try {
            FileOutputStream(tmp).use { it.write(packet); it.fd.sync() }
            Files.move(tmp.toPath(),target.toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING)
        } finally { tmp.delete() }
    }
    private fun decrypt(file:File,key:PrivateKey,aad:ByteArray,limit:Long):ByteArray {
        require(file.length() in 284..limit)
        val packet=file.readBytes()
        val raw=wrapCipher(Cipher.DECRYPT_MODE,key).doFinal(packet,0,256)
        val gcm=Cipher.getInstance("AES/GCM/NoPadding")
        gcm.init(Cipher.DECRYPT_MODE,SecretKeySpec(raw,"AES"),GCMParameterSpec(128,packet,256,12))
        raw.fill(0)
        gcm.updateAAD(aad)
        return gcm.doFinal(packet,268,packet.size-268)
    }
    private val diagAad="jp.kinoko.hybrid.preview022/diagnostics/1".toByteArray()
    fun writeNote(d:Demo,c:Checkpoint,saved:Long) {
        check(last==d && previous in 0..1)
        seal(c.bytes(d.id,revision,saved),note(dir,previous),diagAad)
    }
    fun readNote(key:PrivateKey,now:Long):Pair<Checkpoint,Long> {
        val d=checkNotNull(last)
        return Checkpoint.decode(decrypt(note(dir,previous),key,diagAad,25000),d.id,revision,now)
    }
    companion object {
        private fun note(dir:File,n:Int)=File(dir,"note$n.bin")
        fun expire(dir:File,now:Long,all:Boolean=false) {
            for(i in 0..1) {
                val file=note(dir,i)
                if(file.exists() && (all || now-file.lastModified()>=Checkpoint.LIFE))check(file.delete())
                for(name in listOf(".note$i.bin-new",".demo$i.bin-new")) {
                    val temp=File(dir,name)
                    if(temp.exists())check(temp.delete())
                }
            }
        }
    }
    private fun open(file:File,key:PrivateKey):Pair<Long,Demo> {
        val stream=DataInputStream(decrypt(file,key,aad,1048576).inputStream())
        val schema=stream.readLong()
        val rev=when {
            schema>0 -> schema // Legacy synthetic format, no schema prefix
            schema == -3L -> stream.readLong()
            else -> throw UnsupportedOperationException("未対応形式。上書き禁止")
        }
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
        val valid=files.mapNotNull { n -> runCatching { n to open(slot(n),key) }.onFailure { if(it is UnsupportedOperationException)throw it }.getOrNull() }
        val best=valid.maxByOrNull { it.second.first } ?: error("復元不可")
        previous=best.first; revision=best.second.first; last=best.second.second
        return best.second.second to (valid.size!=files.size)
    }
}
