package jp.kinoko.hybrid

import android.content.Context
import android.security.keystore.*
import java.security.*
import java.io.File
import java.security.spec.X509EncodedKeySpec

object Vault {
    private const val alias="kinoko.demo.022"
    private var writer:Store?=null
    private fun dir(c:Context)=c.noBackupFilesDir
    fun exists(c:Context)=(0..1).any { File(dir(c),"demo$it.bin").exists() }
    private fun keys()=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    private fun make(c:Context):Store {
        val keys=keys()
        if(!keys.containsAlias(alias)) {
            check(!exists(c))
            val spec=KeyGenParameterSpec.Builder(alias,KeyProperties.PURPOSE_DECRYPT)
                .setKeySize(2048).setDigests(KeyProperties.DIGEST_SHA256,KeyProperties.DIGEST_SHA1)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_RSA_OAEP)
                .setUserAuthenticationRequired(true)
                .setUserAuthenticationParameters(30,KeyProperties.AUTH_DEVICE_CREDENTIAL)
                .build()
            KeyPairGenerator.getInstance("RSA","AndroidKeyStore").apply { initialize(spec) }.generateKeyPair()
        }
        val plain=KeyFactory.getInstance("RSA").generatePublic(X509EncodedKeySpec(keys().getCertificate(alias).publicKey.encoded))
        return Store(dir(c),plain)
    }
    // Single worker. Never overwrite unexamined files left after a restart.
    fun prepare(c:Context) {
        check(!exists(c))
        writer=make(c)
    }
    fun save(c:Context,d:Demo,n:Checkpoint?):Pair<Long,Boolean> {
        val s=writer ?: run { check(!exists(c)); make(c).also { writer=it } }
        s.save(d)
        val saved=utc()
        val ok=n!=null && runCatching { s.writeNote(d,n,saved) }.isSuccess
        return saved to ok
    }
    fun restore(c:Context):Pair<Track,Boolean> {
        val s=make(c)
        val key=keys().getKey(alias,null) as PrivateKey
        val (data,warning)=s.read(key)
        writer=s
        val track=Track.restore(data)
        track.recoveredReport=runCatching {
            val (n,saved)=s.readNote(key,utc())
            ExitHistory.explain(c,n,saved)
        }.getOrDefault("対応診断なし（未保存・期限・破損等）。観測後は不明")
        return track to warning
    }
    fun clear(c:Context) {
        writer=null
        Store.expire(dir(c),utc(),true)
        for(n in 0..1) File(dir(c),"demo$n.bin").let { check(!it.exists() || it.delete()) }
        File(dir(c),".demo-new").let { check(!it.exists() || it.delete()) }
        keys().deleteEntry(alias)
    }
}
