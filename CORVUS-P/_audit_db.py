import sqlite3, os
for db in ['corvus_red.db','backend/corvus_v3.db']:
    print('==== DB', db, os.path.getsize(db))
    if os.path.getsize(db)==0:
        continue
    con=sqlite3.connect(db)
    cur=con.cursor()
    tabs=[r[0] for r in cur.execute("select name from sqlite_master where type='table' order by name")]
    print('tables:',tabs)
    for t in tabs:
        try:
            n=cur.execute(f'select count(*) from "{t}"').fetchone()[0]
            print(' ',t,n)
            if n:
                cols=[r[1] for r in cur.execute(f'pragma table_info("{t}")')]
                print('    cols:',cols)
                rows=cur.execute(f'select * from "{t}" limit 3').fetchall()
                for row in rows:
                    vals=[]
                    for c,v in zip(cols,row):
                        s=str(v)
                        vals.append(c+'='+s[:90].replace('\n',' '))
                    print('    ', ' | '.join(vals))
        except Exception as e:
            print(' ',t,'ERR',e)
    con.close()
