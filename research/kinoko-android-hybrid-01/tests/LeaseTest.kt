package jp.kinoko.hybrid

private class Model(val now:()->Long):CpuToken {
    var until=-1L
    override val held get()=now()<until
    override fun acquire(ms:Long) { until=now()+ms }
    override fun release(){ check(held);until=-1 }
}
fun main() {
    for(minutes in listOf(1,2,5,10,30,60,180,300)){
        var now=0L
        val pool=mutableListOf<Model>()
        val lease=Lease { Model { now }.also {pool.add(it)} }
        val t=Track(false,0)
        t.sample(0,0)
        lease.reconcile(true,0)
        while(now<minutes*60000L){
            now+=t.nextDelay(now)
            check(lease.held)
            lease.reconcile(true,now)
            check(pool.count{it.held}==1)
            t.age(now);t.sample(now,now)
        }
        check(t.segments==1 && t.path.size==minutes*12+1 && t.metres>0)
        lease.reconcile(false,now);lease.reconcile(false,now)
        check(!lease.held && lease.starts==lease.releases && lease.losses==0 && pool.none{it.held})
        check(lease.duration(now)==now)
        println("PASS simulated ${minutes}min +${t.path.size-1} active points, ${lease.starts} timed locks released, no overlap after renewal")
    }
    var now=0L
    val lease=Lease { Model{now} }
    lease.reconcile(true,now)
    now=Lease.TIMEOUT+1000
    check(!lease.held)
    lease.reconcile(true,now)
    check(lease.losses==1 && lease.held)
    lease.reconcile(false,now)
    check(!lease.held)
    var fail=false
    val faulty=Lease { if(fail)error("injected") else Model{now} }
    faulty.reconcile(true,now)
    fail=true
    now+=Lease.RENEW
    check(runCatching { faulty.reconcile(true,now) }.isFailure)
    check(!faulty.held && faulty.failures==1 && faulty.releases==1)
    println("PASS forced expiry, reacquire, renewal error, idempotent shutdown")
}
