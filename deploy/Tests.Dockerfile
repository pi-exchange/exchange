FROM mcr.microsoft.com/dotnet/sdk:10.0
WORKDIR /source
COPY global.json ./
COPY src/Novcic.Core/ src/Novcic.Core/
COPY tests/Novcic.Tests/ tests/Novcic.Tests/
RUN dotnet restore tests/Novcic.Tests/Novcic.Tests.csproj && dotnet build tests/Novcic.Tests/Novcic.Tests.csproj -c Release --no-restore
CMD ["dotnet", "test", "tests/Novcic.Tests/Novcic.Tests.csproj", "-c", "Release", "--no-build", "--filter", "FullyQualifiedName~TransferContractTests", "--logger", "console;verbosity=normal"]
