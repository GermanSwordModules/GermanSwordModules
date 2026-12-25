#!/bin/bash

# Upload staging folder: copy its alpha/ and beta/ to sword.luki.org
REPOFOLDER=../sword.luki.org/
mkdir -p $REPOFOLDER/alpha $REPOFOLDER/beta
# Create folders
mkdir -p build/alpha/sword/modules/genbook/rawgenbook
mkdir -p build/alpha/sword/mods.d
mkdir -p build/alpha/sword/packages
mkdir -p build/beta/sword/modules/genbook/rawgenbook
mkdir -p build/beta/sword/mods.d
mkdir -p build/beta/sword/packages
mkdir -p build/alpha/sword/modules/comments/zcom
mkdir -p build/alpha/sword/modules/texts/ztext

home=$(pwd)
shopt -s globstar

## build alpha genbooks
for i in alpha/genbook/**/*.conf; do # Whitespace-safe and recursive
	base_name=$(basename -s .conf ${i})
	headline=$(head -n 1 $i)
	headline=${headline:1:-1}
	xml_file=${i%.conf}.xml
	echo "====================="
    echo "Processing $base_name"
    echo "Headline: $headline"
    mkdir -p build/alpha/sword/modules/genbook/rawgenbook/$base_name
    cp $i build/alpha/sword/mods.d
    # xml2gbs
    cd build/alpha/sword/modules/genbook/rawgenbook/$base_name
    xml2gbs $home/$xml_file $base_name
    cd -
    # copy figures (use dirname of conf so grouped-author folders work too)
    img_dir=$(dirname "$i")
    cp "$img_dir"/*.png build/alpha/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    cp "$img_dir"/*.jpg build/alpha/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    cp "$img_dir"/*.jpeg build/alpha/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    # copy graticule.tsv if present (map-atlas modules only): precomputed
    # lat/lon calibration for Phos's Actors & Locations map feature, read
    # from the module's own installed folder (see Phos's
    # unit_mapindex.pas / GraticuleSeedForModule) -- ships and updates on
    # this module's own release cycle instead of Phos's.
    cp "$img_dir"/graticule.tsv build/alpha/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    # copy reading-plan companions if present (*Plan modules only): the
    # .properties (AndBible) and _text.json (Phos) pair named by the conf's
    # AndBibleProvidesReadingPlan / PhosReadingPlanText entries. Both are read
    # straight out of the module's DataPath folder (see Phos's
    # unit_readingplan.pas / LoadPlanFile + LoadTextCompanion), so they must
    # ship inside the module dir alongside the compiled stub genbook. Their
    # filenames carry no "deu" prefix even though the folder does -- the conf
    # names them literally, so copy without renaming.
    cp "$img_dir"/*.properties build/alpha/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    cp "$img_dir"/*_text.json build/alpha/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    # make zip genbook
    cd build/alpha/sword/
    #zip -r ${base_name:3}.zip mods.d/$base_name.conf modules/genbook/rawgenbook/$base_name/*
    zip -r ${headline}.zip mods.d/$base_name.conf modules/genbook/rawgenbook/$base_name/*
    cd -
    # move zip file
    mv build/alpha/sword/${headline}.zip build/alpha/sword/packages/
done

# build alpha comments
for i in alpha/comments/**/*.conf; do # Whitespace-safe and recursive
	base_name=$(basename -s .conf ${i})
	headline=$(head -n 1 $i)
	headline=${headline:1:-1}
	xml_file=${i%.conf}.xml
    echo "Processing $base_name"
    mkdir -p build/alpha/sword/modules/comments/zcom/$base_name
    cp $i build/alpha/sword/mods.d
    # osis2mod
    cd build/alpha/sword/modules/comments/zcom/$base_name
    # Versification comes from the module's own .conf, not a hardcoded value.
    # Every conf in this repo declares Versification=Luther while this line
    # used to build with -v German, and the two differ in 258 chapters -- so
    # the data layout disagreed with what the conf tells a reader, and verse
    # lookups landed on the wrong text wherever the systems diverge.
    v11n=$(grep -i '^Versification' "$home/$i" | head -1 | cut -d= -f2 | tr -d ' \r')
    v11n=${v11n:-KJV}
    # osis2mod is chatty: it prints one INFO(LINK) line per verse it links into
    # a range, which for a commentary with many ranged sections is tens of
    # thousands of lines (21,257 for deuKeilDelitzsch). Sent to a per-module
    # log so the console shows progress instead of a wall of text that looks
    # like a hang. Errors and warnings are echoed back.
    #
    # 15s, per user preference. Every module that builds at all does so in 0-1s
    # (deuKeilDelitzsch, the largest at 33 MB, takes 1 second), so this is ample
    # headroom while keeping the build quick when a module hangs.
    #
    # Four modules DO hang indefinitely in osis2mod and are cut off here:
    # deuEvangeliumsLieder, deuGaebeleinAltesTestament, deuMacArthurKommentar,
    # deuMacDonaldKommentar. That is not the timeout's fault -- they hang with
    # any versification, tested. The difference from the former `timeout 10` is
    # that the failure is now REPORTED instead of leaving a half-written module
    # that looked like a successful build. Likely cause: heavily overlapping
    # annotateRef values (709 of 1807 refs overlap in deuEvangeliumsLieder);
    # kd_report.py in the KeilDelitzsch project counts them, and
    # kd_verse.assign_disjoint() is the fix.
    log="$home/build/osis2mod-$base_name.log"
    if timeout 15 osis2mod . - < "$home/$xml_file" -v "$v11n" > "$log" 2>&1; then
        grep -iE "warning|error|fatal" "$log" | grep -v "INFO" | head -5 || true
        echo "    ok ($v11n, $(wc -l < "$log") lines logged)"
    else
        echo "    FAILED or timed out -- see $log" >&2
    fi
    cd -
    # copy figures 
    cp alpha/comments/$base_name/*.png build/alpha/sword/modules/comments/zcom/$base_name/
    cp alpha/comments/$base_name/*.jpg build/alpha/sword/modules/comments/zcom/$base_name/
    cp alpha/comments/$base_name/*.jpeg build/alpha/sword/modules/comments/zcom/$base_name/
    # make zip genbook
    cd build/alpha/sword/
    zip -r ${headline}.zip mods.d/$base_name.conf modules/comments/zcom/$base_name/*
    cd -
    # move zip file
    mv build/alpha/sword/${headline}.zip build/alpha/sword/packages/
done

cd $home 

# build alpha bible texts
for i in alpha/texts/**/*.conf; do # Whitespace-safe and recursive
	base_name=$(basename -s .conf ${i})
	headline=$(head -n 1 $i)
	headline=${headline:1:-1}
	xml_file=${i%.conf}.xml
    echo "Processing $base_name"
    mkdir -p build/alpha/sword/modules/texts/ztext/$base_name
    cp $i build/alpha/sword/mods.d
    # osis2mod
    cd build/alpha/sword/modules/texts/ztext/$base_name
    # same fix as for the commentaries above: versification from the conf, and
    # no timeout that silently truncates a large module
    v11n=$(grep -i '^Versification' "$home/$i" | head -1 | cut -d= -f2 | tr -d ' \r')
    v11n=${v11n:-KJV}
    log="$home/build/osis2mod-$base_name.log"
    if timeout 15 osis2mod . - < "$home/$xml_file" -v "$v11n" > "$log" 2>&1; then
        echo "    ok ($v11n)"
    else
        echo "    FAILED or timed out -- see $log" >&2
    fi
    cd -
    # copy figures 
    cp alpha/texts/$base_name/*.png build/alpha/sword/texts/ztext/$base_name/
    cp alpha/texts/$base_name/*.jpg build/alpha/sword/texts/ztext/$base_name/
    cp alpha/texts/$base_name/*.jpeg build/alpha/sword/texts/ztext/$base_name/
    # make zip genbook
    cd build/alpha/sword/
    zip -r ${headline}.zip mods.d/$base_name.conf modules/texts/ztext/$base_name/*
    cd -
    # move zip file
    mv build/alpha/sword/${headline}.zip build/alpha/sword/packages/
done

## build alpha lexdict
for i in alpha/lexdict/**/*.conf; do # Whitespace-safe and recursive
	base_name=$(basename -s .conf ${i})
	headline=$(head -n 1 $i)
	headline=${headline:1:-1}
	xml_file=${i%.conf}.xml
    echo "Processing $base_name"
    mkdir -p build/alpha/sword/modules/lexdict/rawld4/$base_name
    cp $i build/alpha/sword/mods.d
    # xml2gbs
    cd build/alpha/sword/modules/lexdict/rawld4/$base_name
    tei2mod . $home/$xml_file
    cd -
    # copy figures 
    cp alpha/lexdict/$base_name/*.png build/alpha/sword/modules/lexdict/rawld4/$base_name/
    cp alpha/lexdict/$base_name/*.jpg build/alpha/sword/modules/lexdict/rawld4/$base_name/
    cp alpha/lexdict/$base_name/*.jpeg build/alpha/sword/modules/lexdict/rawld4/$base_name/
    # make zip file
    cd build/alpha/sword/
    zip -r ${headline}.zip mods.d/$base_name.conf modules/lexdict/rawld4/$base_name/*
    cd -
    # move zip file
    mv build/alpha/sword/${headline}.zip build/alpha/sword/packages/
done

## build alpha reading plans (AndBible reading-plan modules: conf + .properties
## only, no genbook/osis source -- nothing to run through xml2gbs/osis2mod/tei2mod)
for i in alpha/readingplans/**/*.conf; do # Whitespace-safe and recursive
	base_name=$(basename -s .conf ${i})
	headline=$(head -n 1 $i)
	headline=${headline:1:-1}
	props_file=${i%.conf}.properties
    echo "Processing $base_name"
    mkdir -p build/alpha/sword/modules/texts/ztext/$base_name
    cp $i build/alpha/sword/mods.d
    cp $props_file build/alpha/sword/modules/texts/ztext/$base_name/
    # make zip file
    cd build/alpha/sword/
    zip -r ${headline}.zip mods.d/$base_name.conf modules/texts/ztext/$base_name/*
    cd -
    # move zip file
    mv build/alpha/sword/${headline}.zip build/alpha/sword/packages/
done
# build mods.d.tar.gz
cd build/alpha/sword/
tar -czf mods.d.tar.gz mods.d/*
cd -
# copy to repo
cp -r build/alpha/sword/packages $REPOFOLDER/alpha/
cp -r build/alpha/sword/mods.d $REPOFOLDER/alpha/
cp  build/alpha/sword/mods.d.tar.gz $REPOFOLDER/alpha/
#cp  -r build/alpha/sword/modules $REPOFOLDER/alpha/

## build beta genbooks
for i in beta/genbook/**/*.conf; do # Whitespace-safe and recursive
	base_name=$(basename -s .conf ${i})
	xml_file=${i%.conf}.xml
    echo "Processing $base_name"
    mkdir -p build/beta/sword/modules/genbook/rawgenbook/$base_name
    cp $i build/beta/sword/mods.d
    # xml2gbs
    cd build/beta/sword/modules/genbook/rawgenbook/$base_name
    xml2gbs $home/$xml_file $base_name
    cd -
    # copy figures (use dirname of conf so grouped-author folders work too)
    img_dir=$(dirname "$i")
    cp "$img_dir"/*.png build/beta/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    cp "$img_dir"/*.jpg build/beta/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    cp "$img_dir"/*.jpeg build/beta/sword/modules/genbook/rawgenbook/$base_name/ 2>/dev/null || true
    # make zip file
    cd build/beta/sword/
    zip -r ${base_name:3}.zip mods.d/$base_name.conf modules/genbook/rawgenbook/$base_name/*
    cd -
    # move zip file
    mv build/beta/sword/${base_name:3}.zip build/beta/sword/packages/
done
# build mods.d.tar.gz
cd build/beta/sword/
tar -czf mods.d.tar.gz mods.d/*
cd -
cd $home
# copy to repo
cp -r build/beta/sword/packages $REPOFOLDER/beta/
cp -r build/beta/sword/mods.d $REPOFOLDER/beta/
cp  build/beta/sword/mods.d.tar.gz $REPOFOLDER/beta/
#cp  -r build/beta/sword/modules $REPOFOLDER/beta/
