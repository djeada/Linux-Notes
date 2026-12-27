# varies: /(?<=Linux )\d+\.\d+\.\d+\S*/
echo 'debconf debconf/frontend select Noninteractive' | sudo debconf-set-selections
cd /home/ada
